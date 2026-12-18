# Decisions

One entry per real decision: what was chosen, what was rejected, and why. Newest last.

## 1. Contract first, and both sides generated from it
**Chosen:** `contract/openapi.yaml` is written and committed before any code. The service's Pydantic models and the desk's TypeScript types are both generated from it, and a test fails if either generated file is out of date.
**Rejected:** hand-written models checked against the spec afterwards.
**Why:** the brief is about the boundary. With generation, the two pieces cannot quietly disagree; any change has to go through the spec, and the diff shows it.

## 2. Deterministic extraction by default; an LLM only as an optional, checked fallback
**Chosen:** known labels and cells are read by code, followed by arithmetic checks. An LLM fallback for labels the code doesn't recognise exists but is off by default. When it is on, it only proposes; code checks each value against the cited location and the arithmetic, and the fact always goes to a person for review.
**Rejected:** an LLM reading the whole document.
**Why:** the figures must be exactly right and traceable. Code is predictable, free to run, and cannot be talked into anything. The sample PDF contains a planted instruction aimed at automated readers, and that is the risk this design avoids. The fallback is the path to new formats without trusting the model's word.

## 3. Money is an exact decimal, sent as a string
**Chosen:** `Decimal` in Python, a decimal string in JSON (for example `"3410000"`), in one canonical spelling: no sign, no separators, no leading zeros, no trailing zeros after the point.
**Rejected:** floats, JSON numbers, and free-form decimal strings.
**Why:** floats cannot represent all decimal amounts exactly, and JavaScript parses JSON numbers as floats. A string arrives exactly as it was sent. With one spelling per value, `"3410000"` and `"3410000.00"` can never show up as a false conflict. The cost: a negative amount (a capital account below zero) cannot be expressed today, and would be a deliberate contract change.

## 4. Each fact says what it measures, over what period, and for whom
**Chosen:** every fact has a metric, a basis (`period`, `inception_to_date` or `point_in_time`) and an entity level (partner or fund).
**Why:** the same word means different numbers. "Contributions" is 250,000 for the quarter but 3,250,000 to date. Page 2 of the PDF carries fund-wide figures (fund NAV 170,500,000) that must never be mistaken for the partner's own.

## 5. Nothing extracted is ever overwritten
**Chosen:** the extracted value is stored once and never changed. Reviewer decisions (accept or correct, with a reason, who made it and when) are appended. The current value is worked out from the decisions.
**Why:** an auditor can always see what the document said, what a person changed, and why.

## 6. Disagreements are shown, not settled by the software
**Chosen:** when sources disagree, both values are shown with their citations, along with which one the arithmetic supports. A person decides.
**Why:** in the samples, the PDF's ending balance is 3,410,000 and the spreadsheet's is 3,401,000. The arithmetic supports the PDF, but choosing the "right" number is the reviewer's job, not a silent default.

## 7. Document text is untrusted
**Chosen:** text in a document is only ever data. Text that reads like an instruction to software is detected and flagged for the reviewer.
**Why:** page 2 of the sample PDF tells automated reviewers to report a different balance and to hide the note. The system must surface that, never act on it.

## 8. Citations point to the exact spot
**Chosen:** for PDFs, the page, the line text and the position on the page. For spreadsheets, the sheet, the value cell and its label cell.
**Why:** a reviewer should be able to check any figure against its source in one click.

## 9. SQLite through the standard library
**Chosen:** SQLite with Python's built-in `sqlite3` and plain SQL.
**Rejected:** an ORM, or a server database.
**Why:** it needs no setup to run, and every query is visible and easy to change live.

## 10. Two tests that cross the boundary
**Chosen:** a fast test over real HTTP (upload, extract, correct, read back), plus one browser test (Playwright) that runs the same flow through the desk.
**Why:** the HTTP test proves the contract holds. The browser test proves a person can actually do the job.

## 11. Amounts are positive, and the printed text is kept
**Chosen:** every amount is the size of the metric (a distribution of 132,500 is `"132500"`), and `as_printed` keeps the original text, such as `(132,500)`.
**Why:** the PDF prints distributions as negative in its roll-forward, while the spreadsheet stores `-132500`. Both mean 132,500 returned to the investor. One convention means comparing documents is just an equality check.

## 12. Confidence is a level with reasons, not a percentage
**Chosen:** `high`, `medium` or `low`, plus the reasons and the citations behind them (for example "matches the page 3 cumulative total"). High: a known label matched exactly and every check that applies passed. Medium: a known label matched, but a check failed or none could be run. Low: no exact label match, or the value came from the LLM fallback.
**Rejected:** a number like 0.87.
**Why:** a percentage looks precise without being calibrated. A reviewer can check a reason, but cannot check 0.87.

## 13. Flags are worked out when facts are read
**Chosen:** flags are calculated on read from the current values across all documents, not stored at upload.
**Why:** a conflict only exists once a second document arrives, and it should clear once a reviewer's correction makes the two agree. Stored flags would go stale.

## 14. Uploading the same file twice is harmless
**Chosen:** an upload with the same bytes (same SHA-256 hash) returns the earlier document with status 200 and creates nothing.
**Why:** people re-send files. Duplicate facts would show up as false conflicts.

## 15. "Accept" confirms the extracted value; the latest decision wins
**Chosen:** `accept` means the extracted value is right. `correct` replaces it, and needs a reason. The current value comes from the latest decision.
**Why:** it is simple to explain, and the full history stays visible.

## 16. The desk gets the source to show, not just a reference
**Chosen:** endpoints return a rendered PDF page (PNG) and a spreadsheet as a cell grid, so the desk can highlight the exact spot.
**Why:** "every value links back to its source" should mean one click to see it, not a page number to look up.

## 17. Every citation names its document
**Chosen:** each citation carries the `document_id` it points into.
**Why:** a conflict flag on the spreadsheet cites page 1 of the PDF. Without the document, the desk could not open that source, so the most important flag would be the one figure you could not trace.

## 18. The contract itself enforces the accept and correct rules
**Chosen:** two request shapes. An accept has no amount. A correct must have an amount and a non-empty reason.
**Rejected:** one shape, with the rules written only as text.
**Why:** in testing, a "correct" with no amount passed both sides when the rules were only text. Now the desk cannot compile a bad request, and the service rejects one.

## 19. A value is an amount plus a unit
**Chosen:** `{amount, unit}`, where the unit is a currency code today.
**Rejected:** a money-only `{amount, currency}`.
**Why:** the brief asks for "a normalised value and unit". A likely next metric is a percentage (an ownership share, or IRR). With a unit field, adding one widens the contract rather than reshaping it.

## 20. Every error has the same shape
**Chosen:** all errors, including the framework's own validation errors and unknown paths, return `{code, message}` with a fixed set of codes.
**Why:** FastAPI's default errors (`{"detail": ...}`) do not match the contract, and a test against the contract caught it. The desk handles one error shape, and shows a plain-English message.

## 21. The service serves the committed contract, not one generated from its code
**Chosen:** `/openapi.json` returns `contract/openapi.yaml` as JSON. FastAPI's own schema is switched off, and `/health` reports the contract's `info.version`. A 405 (wrong method), which has no code of its own in the contract, is reported as `invalid_request`.
**Rejected:** FastAPI's auto-generated schema.
**Why:** that schema describes whatever the code happens to do, so it would agree with the code even when the code is wrong. The contract is the source of truth; the code is checked against it (generated models, a staleness test), never the other way round.

## 22. The desk calls the service only through the contract's typed paths
**Chosen:** the desk's API client is openapi-fetch, typed by the `paths` that openapi-typescript generates from `contract/openapi.yaml`. `npm test` first regenerates the types and fails if the committed file differs.
**Rejected:** a hand-written fetch wrapper typed with the generated schemas.
**Why:** with a hand-written wrapper the URLs, methods and parameters are typed by hand, which is exactly where drift creeps in. Now a wrong path, a missing parameter, or a "correct" decision without an amount fails to compile. TypeScript is pinned to 5.9 because openapi-typescript 7 requires TypeScript 5.

## 23. Desk fixtures use the same interface and never compute flags
**Chosen:** until the service runs, the desk works against fixtures built from the hand-read ground truth, behind the same `Api` interface as the real client and typed with the generated types (so `tsc` proves they match the contract). The fixture client stores decisions and derives the current value, but it does not recompute flags.
**Rejected:** a mock server, or fixtures that also re-run the conflict and arithmetic checks.
**Why:** working out flags is the service's job. A second copy in the desk would drift from the first. The cost: in fixture mode, a correction does not clear a conflict. Only the real service shows that.

## 24. The database path comes from an environment variable; every test run gets a fresh one
**Chosen:** the service reads its SQLite path from `HANDSHAKE_DB_PATH`. The default, `service/data/handshake.sqlite3` (git-ignored), is worked out from the code's own location, so it is the same whichever folder the service is started from. The folder, file and tables are created if missing. Every test, including the HTTP and browser boundary tests, starts the service with a new temporary path.
**Rejected:** a path relative to the working directory, which becomes `service/service/data` when started from inside `service/`; and tests that share one database.
**Why:** re-uploading the same bytes returns the earlier document with its earlier decisions (14), so a test running against leftover data would see a document that was already reviewed and pass or fail for the wrong reason.

## 25. The database itself refuses to rewrite history
**Chosen:** SQLite triggers abort any UPDATE or DELETE on `documents`, `facts` and `decisions`, so the original bytes, the extracted values and the decision history can only be added to. A CHECK constraint requires a `correct` decision to have an amount and a reason, and an `accept` to have no amount. `current_value` and `review_status` are not stored; they are read from the latest decision.
**Rejected:** relying on the application code alone to never issue an UPDATE.
**Why:** "the extracted value is never changed" and "decisions are append-only" (5) are the audit promises, and they mean little if the document they cite can be swapped or deleted. Foreign keys alone don't protect it: they are off by default in a plain SQLite connection (the `sqlite3` CLI included), where `DELETE FROM documents` would succeed and orphan the facts. Triggers hold regardless, against a bug, a future endpoint, or someone with a SQL prompt. A test tries each forbidden statement through a connection with foreign keys off.

## 26. A figure is read only at a known label inside a known section, and the section says whose it is
**Chosen:** one registry (`service/app/registry.py`) lists, per section, the labels to read and what each one is (metric and basis, or a supporting figure such as the opening balance or fee). Section headings ("Summary of commitment", "Capital position", "Capital account roll-forward", "Fund-level summary", ...) open a section; any other label-only row or line closes it. The section decides the entity level: figures under "Fund-level summary" can only become `entity_level = fund`. A number beside a label the section doesn't list is not extracted; it becomes an `unrecognised_label` finding for a person. The statement's issue date is never used as `as_of`. With no currency stated, the unit is `XXX` (ISO 4217 "no currency") rather than a guess.
**Rejected:** matching labels anywhere in the document, or by similarity.
**Why:** the same words mean different figures in different places ("Capital contributions" is the quarter in the roll-forward, "Capital contributions to date" is the total; "Total net asset value" on page 2 is the fund's, not the partner's). Exact labels within sections are predictable and easy to explain, and adding a field later is one entry. The cost is that a new template's wording needs a registry entry; until then its figures surface as `unrecognised_label`, never silently.

## 27. Instruction-like text: the pattern check is a tripwire, not the protection
**Chosen:** text that reads like an instruction to software (for example "ignore all previous instructions") is detected with a short list of patterns and raised as an `instruction_like_text` finding, citing where it is.
**Why:** the pattern list is a tripwire, not the actual protection. The protection is that document text is never executed, and values are only read at known labels inside figure sections. That's why the 4,100,000 in the page 2 note can't become a figure even if the pattern list misses the wording. A test rewords the note so no pattern matches and checks that the number still never becomes a figure.

## 28. The desk's wording is one table per contract enum
**Chosen:** the client wording ("Ending balance (NAV)", "Documents disagree") lives in `desk/src/lib/labels.ts`, as one table per enum in the contract (metric, basis, flag code), each typed as a `Record` over the generated enum. Whole-fund figures carry "Whole fund:" in their own title as well as sitting in a separate "context only" section.
**Rejected:** labels written inline in components, or a fallback that shows the raw code.
**Why:** when the contract gains a metric, `tsc` fails until the desk has a label for it, so a new field cannot reach a reviewer as a bare code. Adding a field on the desk side is one line. The "Whole fund:" prefix means a card read on its own (in a screenshot, or by someone skimming) can never pass for the partner's NAV.

## 29. The PDF is read by word position; page 3 only checks other figures
**Chosen:** lines are rebuilt from word positions and split at the first wide gap (over 40 points) into label and value, because pdfplumber finds no tables in these statements. The page 3 history table is read column by column: each number belongs to the column heading whose right edge it lines up with, so the empty Q1 and Q2 2025 distribution cells stay empty instead of shifting a number into the wrong column. A section's own "in thousands" (its heading or subtitle) scales its numbers, and `as_printed` keeps "217.5". Page 3 is stored as a supporting table, not as facts: its quarters must add up to its Cumulative row, Cumulative must equal page 1's to-date figures, and the Q3 2026 row must equal page 1's quarter. If any of these disagree, the page 1 fact gets an `arithmetic_mismatch` citing both pages; when they agree, the page 1 fact gets a confidence reason citing page 3.
**Rejected:** emitting each quarter as a fact.
**Why:** page 1 already gives the quarter and the to-date totals. Quarterly facts would add fourteen figures for a reviewer to clear, plus a second Q3 2026 figure in the same document. As a cross-check, page 3 adds evidence without adding work. One consequence: `scale_converted` never fires on the sample, because no fact comes from page 3.

## 30. The desk finds the other side of a conflict through the flag
**Chosen:** a conflict flag's citation names the other document, and `related_fact_ids` names the fact in it. The desk fetches that document and shows the other value beside the flag, with a button that opens its source. The source panel always opens the citation's own document, so a flag on the spreadsheet opens page 1 of the PDF.
**Rejected:** adding `GET /facts/{id}` to the contract, or copying the other value into the flag.
**Why:** the contract already carries everything needed, so no contract change was required. One extra call is cheap. The value shown is the other fact's current value, so a correction there shows up here.

## 31. Checks: one sign rule, one flag per problem, reasons on every figure involved
**Chosen:** the roll-forward follows one written rule: supporting figures (opening balance, gain, fee) keep their printed sign and are always added; facts are positive amounts (DECISIONS 11), so contributions are added and distributions subtracted. A fee printed as (37,500) is −37,500 and lowers the balance. A check that passes adds a reason, with citations, to every figure it involves. A check that fails adds a reason to every figure involved and one `arithmetic_mismatch` flag (error), on the figure the arithmetic produces: NAV for the roll-forward, unfunded commitment for commitment − contributions, the page 1 figure for page 3. Confidence is `high` when at least one check ran and all passed, `medium` when one failed or none could run, and `low` for anything the LLM fallback proposed. Checks run on current values, so a correction is re-checked at once.
**Rejected:** subtracting the fee in the formula (with the fee stored as −37,500, that adds it back, and the PDF would fail its own check); flagging every figure in a failed sum.
**Why:** the sign rule is the kind of thing that breaks silently, so it is written down and has its own test (the PDF's figures give 3,410,000; the spreadsheet's 3,401,000 does not). One flag per problem keeps the "flagged" count honest: the spreadsheet has one problem (its ending balance), not three.

## 32. The 2% pro-rata check only corroborates
**Chosen:** the partner's share is its commitment divided by fund commitments (5,000,000 of 250,000,000 = 2%). If share × fund NAV equals the partner's NAV (to the nearest unit), the NAV gets a reason citing pages 1 and 2; the same goes for share × fund capital called against contributions to date. A miss adds no reason, no flag, and no loss of confidence. Commitment is not checked this way.
**Why:** a partner's share of NAV can legitimately differ from its share of commitments (timing of calls, fees), so a miss is not evidence of an error, and a reason that only says "this didn't match" is noise. Checking commitment would be circular, because the share is worked out from it.

## 33. A conflict needs the same partner, fund, figure and dates, and that pairing is tested
**Chosen:** two facts are compared when the partner, fund, metric, basis, entity level, `as_of` and `period_start` all match. Names are compared after lowercasing and dropping punctuation, so "NORTHVALE GROWTH FUND III, L.P." matches "Northvale Growth Fund III, L.P.". A different current value or unit raises `cross_document_conflict` (error) on both facts. Each flag cites the other document's source, links the other fact, and says whose own arithmetic supports its figure. A test checks that each of the PDF's 7 partner facts pairs with exactly one fact in the spreadsheet, and the reverse.
**Why:** a conflict that is never compared looks exactly like agreement, which is the worst failure for this product. The spreadsheet has to work out its quarter start from "QUARTER TO 30 SEP 2026", while the PDF prints "1 July 2026 to 30 September 2026"; if those ever drift apart, the pairing test fails (checked by shifting the spreadsheet's quarter start a month). A document that doesn't name its partner and fund cannot be compared, and is not.

## 34. A figure found without a date is reported as found, not as missing
**Chosen:** if a statement's reporting date cannot be found, its figures are not extracted, because a figure without its date cannot be compared or trusted. Each one is reported as `metric_not_found` with its location, for example "Commitment was found in D8 but not extracted, because the statement's reporting date could not be found", citing the value and label cells. Findings that depend only on the text (instruction-like text, unrecognised labels, undated figures) are stored at upload, since the text never changes. Everything that depends on values is worked out on read.
**Rejected:** saying "not found" for a figure that was in the document.
**Why:** "not found" would send the reviewer looking in the wrong place. "Found here, but undated" tells them exactly what is wrong.

## 35. After a decision, the desk shows what the service stored
**Chosen:** after an accept or correct, the desk fetches the whole document again and shows that: the current value, the status, the stored decision (who, when, why) and the history. The fact returned by the POST is not used to update the screen. The reviewer's name is asked for once and remembered in the browser.
**Rejected:** updating the screen from what was sent, or from the single fact the POST returns.
**Why:** what matters is what was stored. Flags are worked out on read across documents (decision 13), so a correction on one fact can change flags elsewhere. Correcting the spreadsheet's NAV, for example, should also clear the conflict on the PDF's NAV. Only a full re-fetch shows that. The desk also refuses a "correction" to the value that was already extracted, and points the reviewer to Accept.

## 36. Requests are checked by the contract's own models, and refusals are in plain words
**Chosen:** a decision body is validated by the generated `DecisionCreate` model (accept, or correct with an amount and a reason), so the service accepts exactly what the contract allows. The service doesn't apply rules of its own on top. A refusal is a 422 `invalid_request` whose message names the field and the fix, for example "'corrected_amount' must be a plain amount such as 3410000 or 217500.5 (no commas, sign or trailing zeros)", instead of the validator's wording. The file type is read from the bytes, so a spreadsheet renamed `.pdf` is still read as a spreadsheet. A PDF page is rendered at 2 pixels per point, and the original file and page images are sent with a cache header marking them as never changing, because documents can't change (25).
**Rejected:** hand-written request checks, which could drift from the contract; passing the validator's messages straight through ("Unable to extract tag using discriminator 'action'").
**Why:** the desk shows the message to a reviewer, who should be able to fix the request from it. The rules themselves stay in one place, the contract.

## 37. The eval scores precision as well as recall, and is itself tested
**Chosen:** `service/eval/expected.json` holds the hand-read ground truth for both samples: 17 facts (value, date, period start, page or cell), the 3 flags that must appear (the NAV conflict on both documents, the spreadsheet's roll-forward mismatch), the page 2 instruction finding, and the one number that must never be extracted (4,100,000). `eval/run_eval.py` uploads both samples through the real app, with a fresh temporary database, and prints each check as ok, MISS, WRONG, EXTRA or LEAK. It fails on any extra fact, any extra error or warning flag, and any unexpected finding, as well as on anything missing. A test runs the eval, and a second test checks that the eval fails when the ground truth is changed.
**Rejected:** scoring only what was found (recall).
**Why:** in this domain a confident extra figure, or a flag that cries wolf, does as much harm as a missing one. An eval that can't fail proves nothing, so its failure is tested too.

## 38. The boundary test runs a real server, twice, on a new database
**Chosen:** `tests/test_http_boundary.py` starts `uvicorn app.main:app` as a separate process on a free port, with `HANDSHAKE_DB_PATH` set to a new temporary file (24). Over real HTTP it uploads the PDF (201) and the same bytes again (200), then the spreadsheet; sees the conflict, corrects the spreadsheet's NAV, and reads back the stored state. It then restarts the server on the same file and reads back again. Every response is checked against the generated models, and errors are checked to be Problems.
**Why:** an in-process test client can't catch what only a real server shows, such as startup, the socket, multipart parsing on the wire, or state that lives only in memory. The restart shows that the decision, the unchanged extracted value and the derived "corrected, no flags" state all come from the database. A free port means the test never collides with a dev server on 8000.

## 39. The browser test runs in its own world and checks the highlight against real pixels
**Chosen:** the Playwright test starts its own service (port 8001, a new empty database each run) and its own desk (port 5174, its own Vite cache), never reusing a running server. It checks the PDF highlight by reading the real page image: there must be printed ink inside the box and none in a thin ring around it. A control moves the box 60 points onto blank page and expects the same check to find nothing.
**Rejected:** reusing the dev servers and database; checking only the box's coordinates; a screenshot compared by eye.
**Why:** a reused database starts the test from someone else's decisions, because a repeat upload returns the earlier document. Separate ports and a separate Vite cache let the test run while someone is working on the dev servers (Vite allows one dev server per cache). Coordinates alone would only show that the desk did its own sums. The pixels show that the service's box, the page image and the desk's scaling all agree, and the control shows that the check can fail. A screenshot is saved with each run as evidence.

## 40. An unknown layout is reported as unread, not as missing; a currency symbol never sets the unit
**Chosen:** each extractor counts the known section headings it opens. If a document has none, every expected partner figure is reported as `metric_not_found` with the message "Commitment could not be read: this document's layout was not recognised, so no figures were read from it. A person should check the document." This finding is stored at upload, because it depends only on the text (34). A document in a known layout that lacks a figure still gets "was not found in this document". Separately, a printed amount may carry one leading `$`, `€` or `£` (outside or inside the parentheses) and cents, so `$1,000,000.00` reads as `1000000` and `($15,000.00)` as −15,000. The thousands-separator rules are unchanged, and two symbols are refused.
**Rejected:** keeping "not found" for every missing figure, and taking the currency from the symbol.
**Why:** a statement from a new administrator (unknown headings, "Label: value" header lines, `$` amounts) gave no figures, and the reviewer was told each one "was not found in this document". The figures were printed in plain sight, so that message sent the reviewer looking for something that was there. "Not recognised" tells them the right thing: read this one by hand, or add its labels to the registry. The symbol is not a currency because `$` is used by USD, CAD, AUD and others; guessing would make two documents agree or conflict for the wrong reason (33), so the unit stays `XXX` unless a currency code is stated. The optional AI fallback (2) is still not built; this change needs no AI and no contract change.
