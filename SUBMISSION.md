# Submission write-up

Repository: <https://github.com/iyerbrah/handshake>. Run it with `make setup && make dev`; check it with `make test`. The detailed proof is in [`docs/EVIDENCE.md`](docs/EVIDENCE.md).

## What I built

- **An extraction service** (Python, FastAPI, SQLite). It reads a capital account statement (PDF or XLSX) and returns commitment, contributions, distributions, unfunded commitment and NAV. Each figure carries an exact value and unit, its source (page, line and box, or sheet, value cell and label cell), a confidence level with reasons, and flags. It stores reviewer decisions and never overwrites what it extracted.
- **A review desk** (React, TypeScript). It shows doubtful figures first, in plain English. Every source is one click away, highlighted on the page or the sheet. A person accepts or corrects each figure, and the desk then shows what the service stored.
- **The contract** ([`contract/openapi.yaml`](contract/openapi.yaml)). I wrote it first. Both sides are generated from it, and tests fail if either falls out of step.

## What broke

- **The database could be made to rewrite history.** I'd protected facts and decisions, but not the documents they cite. With foreign keys off, deleting a document orphaned its facts. I found this by tampering with the database by hand, and fixed it with triggers and a test.
- **An unseen layout.** I tried a statement in a different template ("Label: value" headers, `$1,000,000.00` amounts). It found nothing, which is the safe failure. But it told the reviewer each figure was "not found", which was false. It now says the layout wasn't recognised, and it reads `$` and cents amounts. A new layout still needs registry entries (EVIDENCE §7).
- **At the boundary:** there were no mismatches in the API itself. Four came from the desk's hand-made sample data, which guessed at the service's behaviour (a severity, a confidence level, which citations a conflict carries, which figures are related). All four were caught when the desk was compared field by field with the real service (EVIDENCE §5).

## How I checked the output

- **Against hand-read answers:** I read both documents by hand before coding. The eval scores **22/22**: 17 figures, 3 flags, the page-2 finding, and 4,100,000 never extracted. It also fails on anything extra, and I checked that it does.
- **Citations:** I drew every cited box onto the real pages. The browser test counts printed pixels inside the highlight on 3,410,000, with a control that moves the box to prove the check can fail.
- **Two tests that cross the boundary:**
  - one over real HTTP, including a server restart to prove the state comes from the database;
  - one in a real browser: upload, conflict, source, correct, read back.
- **Reviewing the AI:** I ran each slice's code on the real samples myself, not just its tests. EVIDENCE §6 lists ten things the AI got wrong and how each was caught.

## Which parts the AI wrote

Claude Code wrote nearly all the code, tests and first drafts of the docs. It worked in two parallel sessions (service and desk) that met only through the contract, plus a third session that reviewed every slice before I committed it.

My part was the design rules and the decisions, including:
- the contract first;
- no AI in the extraction path, because the PDF contains an injection aimed at AI;
- never overwriting, and never letting software settle a conflict;
- the typed generated client instead of the AI's proposed hand-written one;
- page 3 used only as a check, and the 2% share only as corroboration;
- one flag per problem.

Every choice and what was rejected is in [`docs/DECISIONS.md`](docs/DECISIONS.md).

## What I left out and why

- **The AI fallback for unrecognised layouts.** It's designed (DECISIONS 2) but left off: the model may only point at lines, code reads and checks every value, and a person reviews every one. Turning it on sends client text to a third party, which is the client's decision.
- **OCR and multiple partners per document.** These are outside the samples.
- **Sign-in.** Not asked for.
- **Deployment.** A public deployment of a tool that stores client statements needs access control first.

## What I would do next

1. An export of approved figures with their sources, for the team's own system.
2. A whole-document sign-off, possibly with a second reviewer.
3. The AI fallback behind its checks, so that accepted proposals become new rules.
4. The tests running on GitHub on every push.

## Reply to the change request

The note is in [`docs/CHANGE_REQUEST.md`](docs/CHANGE_REQUEST.md).

- **The approach:** each figure shows last quarter's *approved* value, the change, and its source. A free check comes with it: this statement's opening balance must equal last quarter's closing NAV.
- **Assumptions:** one quarter back, matched like the conflict check, never a blank or zero, both values shown if last quarter's documents disagreed, and no threshold flag until one is agreed.
- **What I need:** last quarter's statements, or an export.
- **What changes:**
  - the contract goes to 0.2.0, with a `previous_quarter` list on each figure and one new flag;
  - the service works it out on read;
  - the desk shows one extra line.

I rehearsed the build once and deleted it, ready to build live.
