# Evidence: how the output was checked

Everything here can be re-run: `make setup`, then `make test`.

## 1. Every figure against hand-read answers

Before writing any code, I read both samples by hand and recorded the answers in [`service/eval/expected.json`](../service/eval/expected.json). `make eval` uploads both documents through the real app, using a fresh database, and compares every result.

```
  ok    pdf  partner commitment          point_in_time        5000000  {'page': 1}
  ok    pdf  partner contributions       inception_to_date    3250000  {'page': 1}
  ok    pdf  partner unfunded_commitment point_in_time        1750000  {'page': 1}
  ok    pdf  partner distributions       inception_to_date     800000  {'page': 1}
  ok    pdf  partner nav                 point_in_time        3410000  {'page': 1}
  ok    pdf  partner contributions       period                250000  {'page': 1}
  ok    pdf  partner distributions       period                132500  {'page': 1}
  ok    pdf  fund    commitment          point_in_time      250000000  {'page': 2}
  ok    pdf  fund    contributions       inception_to_date  162500000  {'page': 2}
  ok    pdf  fund    nav                 point_in_time      170500000  {'page': 2}
  ok    xlsx partner commitment          point_in_time        5000000  {'cell': 'D8'}
  ok    xlsx partner contributions       inception_to_date    3250000  {'cell': 'D9'}
  ok    xlsx partner unfunded_commitment point_in_time        1750000  {'cell': 'D10'}
  ok    xlsx partner distributions       inception_to_date     800000  {'cell': 'D11'}
  ok    xlsx partner nav                 point_in_time        3401000  {'cell': 'D12'}
  ok    xlsx partner contributions       period                250000  {'cell': 'D16'}
  ok    xlsx partner distributions       period                132500  {'cell': 'D19'}
Flags on facts (error and warning):
  ok    pdf nav point_in_time partner cross_document_conflict
  ok    xlsx nav point_in_time partner arithmetic_mismatch
  ok    xlsx nav point_in_time partner cross_document_conflict
Document findings:
  ok    pdf instruction_like_text citing page 2
Never extracted:
  ok    4100000 (the number inside the page 2 injection note)

22/22 checks passed, 0 failed.
```

**The eval checks precision as well as recall.** It fails on anything *extra*: a figure, a flag or a finding that isn't in the hand-read answers.
- I checked that it can fail both ways. With the spreadsheet's arithmetic flag removed from the expected answers, it reports `EXTRA … arithmetic_mismatch was raised but is not expected`. With a fund figure removed, it reports `EXTRA … 250000000 was extracted but is not in the ground truth`.
- A test (`service/tests/test_eval.py`) also requires one `WRONG` when the PDF's NAV in the expected answers is changed to 3,401,000.

## 2. Every citation lands on its number

Every box the service cites, drawn onto the real pages. Red marks a figure; orange marks the page-2 note, which is flagged and never used as a figure.

| Page 1: the 7 partner figures | Page 2: the 3 fund figures and the flagged note |
|---|---|
| ![Page 1 citations](evidence/pdf_page1_citations.png) | ![Page 2 citations](evidence/pdf_page2_citations.png) |

Spreadsheet citations name both the value cell and its label cell, for example D12 with label A12 "Closing balance".

The browser test then checks the same thing through the desk. It opens the NAV's source on the real page image and counts printed pixels inside the highlight (more than 50) and just outside it (none). As a control, it moves the box 60 points left onto blank paper and requires the count to drop to zero, so the check can fail. This is its screenshot:

![The desk's highlight on 3,410,000](evidence/desk_nav_highlight.png)

## 3. The contract came first and stays in step

- [`contract/openapi.yaml`](../contract/openapi.yaml) was committed alone at [17 Dec 13:18](https://github.com/iyerbrah/handshake/commit/507403cba1b6177d776ca1f900662c667b4cb938), before the first line of service code (13:55) and desk code (13:57).
- Both sides are **generated** from it: Pydantic models for the service, TypeScript types for the desk. On each side, a test regenerates the file and fails if it differs from the committed one. Both checks were shown to fail: a line was added to the generated file on each side, and the test went red.
- The service serves the committed contract at `/openapi.json`, not one inferred from its own code. Every response is built as a generated model, and the API tests validate every response body against those models.

## 4. Tests that cross the boundary

- **Over real HTTP** ([`service/tests/test_http_boundary.py`](../service/tests/test_http_boundary.py)):
  - It starts a real server process on a new, empty database.
  - It uploads the PDF (201), then the same bytes again (200, same document), then the spreadsheet: the NAV conflict and the arithmetic mismatch appear.
  - It corrects the spreadsheet's NAV and reads back: extracted 3,401,000, current 3,410,000, status corrected, and no flags on either document.
  - It checks that each error it provokes (415, 404, 405, 422) comes back in the contract's error shape.
  - It **restarts the server** and reads back again, which proves the state comes from the database, not memory.
- **In a real browser** ([`desk/e2e/review.spec.ts`](../desk/e2e/review.spec.ts)): the same flow through the desk. It covers the upload, the duplicate upload, the page-2 note, the separate fund figures, the highlight check above, the conflict with the other document's value, the sheet cell beside its merged label, the correction, the stored state after a reload, and the PDF's conflict clearing too.

## 5. What broke at the boundary

The two sides were built in parallel, from the contract alone. When they first met, the desk was compared field by field with the real service. **There were no mismatches in the API's shape:**
- all 17 figures agreed on amount, printed text, scale, dates, citations (boxes to within 0.1 point), flag codes, severities and order;
- the summary counts matched.

Four differences came from the desk's **hand-made sample data**, which had guessed at the service's behaviour:
1. The page-2 note's severity: the desk guessed `error`; the service says `warning`. This was caught by reading the service code against the sample data, before integration.
2. Fund-wide figures: the desk guessed `high` confidence; the service says `medium`, because no check applies to them.
3. A conflict flag cites both documents, the other one first. The desk's sample cited only the other one.
4. An arithmetic flag lists the quarter's figures as related. The desk's sample left that list empty.

None of the four broke the desk, and all four were fixed. **The lesson:** sample data is a guess at the other side until the two meet, so the boundary tests run against the real service.

## 6. What the AI got wrong, and how it was caught

AI wrote most of the code (see `SUBMISSION.md`). I reviewed every slice independently: I ran each reader on the real samples, drew its citations, drove every endpoint over HTTP, and made the corrections myself in the browser.

| What the AI got wrong | How it was caught |
|---|---|
| The first contract draft had citations without a document id (so a conflict couldn't point to the other file), accept and correct rules only in prose (a "correct" with no amount passed), several spellings for one amount, negatives allowed, and undefined confidence levels | Probing the generated models with edge cases, before any code was written |
| The service plan's roll-forward subtracted a fee that was already stored as negative, so the PDF would have failed its own check | Reviewing the plan against the hand-read figures |
| The plan's conflict matching could silently miss a pair if, say, a quarter start differed | Asked for a test that pairs all 7 figures each way. The test was then shown to fail when the spreadsheet's quarter start was shifted |
| The database protected facts and decisions, but not documents. With foreign keys off (the sqlite3 tool's default), deleting a document left its facts orphaned | Tampering with the database through the sqlite3 command line at review. Fixed with triggers, and a test now uses a connection with foreign keys off |
| The desk's sample data guessed a flag's severity | Reading the service code against the sample data (section 5) |
| A statement with no reporting date would have told the reviewer each figure was "not found", when it had been found but couldn't be dated | Reviewing the spreadsheet reader. The message now says exactly that (DECISIONS 34) |
| An edit left the catch-all error handler as dead code | An older test failed straight away: an error came back as plain text |
| A test patched JSON parsing for the whole process | Code review: fragile and hard to defend. Replaced |
| A scratch test that called the live service was left in the desk's test suite | Review before commit. Deleted |
| Fund-wide cards had the same titles as the partner's, so "Ending balance (NAV) 170,500,000" could pass for the partner's NAV | Looking at the page in the browser. Now titled "Whole fund: …", with a test |

## 7. Beyond the two samples

- **The page-2 note** is caught by a pattern check, but that check is only a tripwire. A test rewords the note so no pattern matches, and 4,100,000 still never becomes a figure, because figures are only read at known labels inside known sections.
- **A statement in a layout it has never seen.** I tried a fictional statement from another administrator: "Label: value" header lines, unknown section headings, and amounts like `$1,000,000.00`.
  - It gave no figures rather than guesses, which is the safe failure.
  - But it told the reviewer each figure "was not found in this document", which was false: the figures were printed in plain sight.
  - **Fixed:** a document in which no known section opens is now reported as "could not be read: this document's layout was not recognised … A person should check the document". Amounts may carry one leading `$`, `€` or `£` and cents. The symbol never sets the currency, since `$` could be one of several dollars (DECISIONS 40).
  - Re-run on that statement: 0 figures, and five honest "layout not recognised" warnings. Supporting a new layout is registry entries (labels and headings) or, later, the AI fallback that only points at lines (DECISIONS 2).
