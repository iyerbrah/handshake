# Handshake

Document extraction service and review desk: every figure cites its source. Built from the brief at <https://github.com/shrivatsas/handshake>.

A fund administrator's operations team receives partner capital account statements in many formats. This project pulls out the key figures (commitment, contributions, distributions, NAV), links every figure to the exact page or cell it came from, flags anything doubtful, and lets a person accept or correct each figure before anyone relies on it.

It is built as two pieces that agree through a written contract:

| Piece | What it does | Stack |
|---|---|---|
| `service/` | Extraction service. Reads an uploaded document, returns each figure with its citation, confidence and flags, and stores reviewer decisions. | Python 3.12, FastAPI, SQLite |
| `desk/` | Review desk. Uploads a document, shows each figure beside its source, puts doubtful figures first, and records accept or correct. | React, TypeScript, Vite |
| `contract/openapi.yaml` | The contract between them. Written first; both sides are generated from it. | OpenAPI 3.1 |

## Run it

You need Python 3.12, Node 20.19 or later, and `make`.

```
make setup     # once: installs both pieces and the browser for the end-to-end test
make dev       # the service on :8000 and the desk on :5173; Ctrl+C stops both
```

Open <http://localhost:5173> and upload the two files in `samples/`.

```
make test      # everything below, in order; ends with "All checks passed."
```

| Command | What it does |
|---|---|
| `make test-service` | Service tests, including the check that the generated models match the contract, and a test that drives a real server over HTTP |
| `make eval` | Scores both samples against hand-read ground truth (`service/eval/expected.json`): every figure, every expected flag, nothing extra |
| `make test-desk` | Checks the desk's generated types match the contract, then unit tests and a type check |
| `make e2e` | One browser test: upload, review the conflict, check the highlight on the source, correct, read back. It starts its own service (:8001) and desk (:5174) on a new empty database |
| `make gen` | Regenerates both sides from the contract after a contract change |
| `make fixtures` | The desk alone, on built-in copies of the sample results; no service needed |

Each piece also runs on its own:

```
cd service && .venv/bin/uvicorn app.main:app --port 8000   # API docs at http://localhost:8000/docs
cd desk && npm run dev                                     # set HANDSHAKE_API_TARGET to point it at another service
```

The service keeps its database in `service/data/handshake.sqlite3` (set `HANDSHAKE_DB_PATH` to move it). Delete that file to start again.

## What to try

1. Upload the PDF, then the spreadsheet. Upload the PDF again: nothing new is created.
2. Open the spreadsheet. Its ending balance (NAV) of 3,401,000 is at the top with two problems: the PDF says 3,410,000, and the spreadsheet's own movement rows add up to 3,410,000.
3. Click any citation to see the source with the figure highlighted: the cell in the sheet, or the box on the page image.
4. Correct it to 3,410,000 with a reason. Both problems clear, on both documents. The extracted 3,401,000 is kept beside the correction.
5. Open the PDF. Page 2 holds a note addressed to "automated reviewers" asking for 4,100,000. It is shown as a warning and was not followed.

## How it works, briefly

- **Contract first.** `contract/openapi.yaml` was committed before any code. The service's Pydantic models and the desk's TypeScript types are generated from it, and a test on each side fails if they fall out of step.
- **No AI in extraction.** Figures are read only at known labels inside known sections (`service/app/registry.py`), and then checked by arithmetic: the quarter's roll-forward, commitment minus contributions, the page 3 history, and the partner's 2% share of the fund. Text in a document is data, never instructions.
- **Every figure cites its source:** page, line and box for a PDF; sheet, value cell and label cell for a spreadsheet.
- **Nothing is overwritten.** The extracted value never changes. Each decision is appended, and the database refuses updates and deletes. The current value is the latest decision.
- **Flags are worked out when read**, from current values. That is why a correction clears a conflict at once.

Every choice, and what was rejected, is in [`docs/DECISIONS.md`](docs/DECISIONS.md).

## Assumptions

Each of these is a choice the code makes on purpose. Each is one place to change.

- **NAV means the partner's own capital account balance.** The fund's total NAV (page 2 of the PDF) is kept as a separate, fund-wide figure and is never used as the partner's. *(Section rules in `registry.py`.)*
- **Figures are dated by the end of the statement period**, not by the date the statement was issued. A statement with no reporting date yields no figures, and the reviewer is told that each figure was found but could not be dated. *(Extractors; DECISIONS 34.)*
- **Two figures conflict only when they are about the same thing:** the same partner and fund (ignoring case and punctuation), the same figure, the same basis, the same dates. Amounts must match exactly. There is no tolerance. *(`conflict_key` in `checks.py`.)*
- **No currency conversion.** Figures in different currencies never count as agreeing. If the currency is missing, the code uses `XXX` (ISO 4217's code for "no currency") rather than guessing one.
- **One partner per document.**
- **Text-based files only.** A scanned PDF with no text layer gives no figures, and each expected figure is reported as unreadable because the layout was not recognised. There is no OCR.
- **Extraction happens during the upload request.** That is fine for statements a few pages long.
- **A reviewer can only accept or correct.** "Accept" means the extracted value is right; the latest decision counts. The reviewer is a name typed into the desk, because sign-in was out of scope.
- **Unknown labels are flagged, not guessed.** A new administrator's wording shows up as "unrecognised label" with its location, until someone adds one line to the registry.
- **An unknown layout is reported as one, not as missing figures.** If a document has no section heading the rules know, each expected figure is reported as "could not be read: this document's layout was not recognised", never as "not found". *(`ingest.py`; DECISIONS 40.)*
- **Amounts may carry one leading `$`, `€` or `£`, and cents** (`$1,000,000.00`, `($15,000.00)`). The symbol never sets the currency, since `$` could be US, Canadian or Australian dollars. The currency comes only from a stated code. *(`money.py`.)*

## Not built

- **The optional AI fallback for unrecognised labels.** It is designed (DECISIONS 2) but switched off and not built: it could only propose figures, code would check each one against its cited location and the arithmetic, and a person would always review them.
- **OCR, sign-in and deployment.**

## Layout

```
contract/   the API contract (source of truth)
service/    extraction service; service/eval/ holds the ground truth and scorer
desk/       review desk; desk/e2e/ holds the browser test
samples/    the two synthetic sample documents from the brief
docs/       DECISIONS.md: what was decided, what was rejected, and why
SUBMISSION.md  the one-page write-up
```
