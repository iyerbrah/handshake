# Change request: show the previous quarter's value next to each figure

Received 17 Dec 2026, from the client:

> "When we review a statement, the first thing we do is compare every figure with the previous quarter. Could you show the previous quarter's value next to each figure? I'd like to use this on this week's statements, so let me know how you'd approach it and what you need from me."

Not built yet, as agreed. This note is the plan, the questions, and what changes.

## What the reviewer would see

Under each figure, one more line:

> **Previous quarter (30 Jun 2026):** USD 3,150,000 · up USD 260,000 · reviewed · *source*

- The value is the one the team **approved** last quarter: the corrected value if someone corrected it, otherwise the extracted value marked "not yet reviewed".
- *Source* opens last quarter's document at the page or cell, just like every other citation.
- When nothing is on file: **"No previous quarter on file"**. Never a blank, and never a zero.

One check comes almost free. Every statement prints an **opening balance**, which must equal last quarter's **ending balance (NAV)**. If it doesn't, this quarter's NAV is flagged for a person to review. Both samples print 3,150,000 as the opening balance for Q3 2026.

## Questions for the client

1. **Where should last quarter's figures come from?** The system has no Q2 data yet. The simplest route is for the team to upload last quarter's statements once, through the same upload screen. Or is there an export of the figures they approved last quarter, and in what format?
2. **Which value counts as "previous"?** Last quarter's *approved* figure is my assumption. The other choice is what *this* statement prints about last quarter. They can differ when an administrator restates figures, and that is exactly when the team would want to know.
3. **Should a large movement be flagged** (for example, NAV down more than 10%)? If so, what threshold? Without one, the change is shown and the judgement stays with the reviewer.

**If uploading last quarter's statements is not practical this week:** the desk can instead show what this quarter's statement itself says about last quarter, clearly labelled as such.
- The opening balance gives last quarter's NAV, in both formats.
- The PDF's history table (page 3) gives last quarter's contributions and distributions, and their totals to date.
- Neither sample prints last quarter's commitment or unfunded commitment. Those would show "not on file".

## Assumptions, unless told otherwise

- **"Previous quarter"** is the quarter ending three months before this statement's period end: 30 Jun 2026 for a Q3 2026 statement. For figures that cover only the quarter (contributions and distributions for the period), it means last quarter's figures for its own quarter.
- **Figures are matched the same way the conflict check matches them:** same partner and fund (ignoring case and punctuation), same figure, same basis, same fund-or-partner level.
- **If last quarter's two documents disagree, both are shown.** The disagreement is already flagged on last quarter's figures.
- **Change is not worked out across currencies.**
- **Only one quarter back.** There is no search for older quarters if the last one is missing.

## Which piece and which part of the contract change

**Contract** (`contract/openapi.yaml`, version 0.1.0 → 0.2.0). Both sides regenerate from it, as now.
- `Fact` gains a required `previous_quarter`: a list of `PreviousValue`. An empty list means nothing is on file, so there is no null to handle.
- New `PreviousValue`:
  - `fact_id` and `document_id`: the earlier figure;
  - `value`: its current value;
  - `as_of` and `period_start`;
  - `review_status` and `citation`;
  - `change`: this figure minus that one, worked out by the service so no money arithmetic happens in the browser. It is null when the currencies differ.
- New `SignedDecimalString` for `change`, because amounts elsewhere are never negative: `^(0|-?(0\.\d*[1-9]|[1-9]\d*(\.\d*[1-9])?))$`.
- New flag code `opening_balance_mismatch`.

**Extraction service**
- In `checks.py`, look up the previous figure when a document is read. It uses the conflict check's key, with the dates moved back one quarter. Because it is worked out on read, like the flags (DECISIONS 13), a correction to last quarter appears this quarter at once.
- Also in `checks.py`, the opening-balance check. The opening balance is already extracted, as a supporting figure for the roll-forward.
- **Unchanged:** the readers, the database and the stored data. Nothing needs migrating.

**Review desk**
- The previous-quarter line on each figure card, reusing the existing citation button. It already opens the other document, as the conflict view does.
- A wording entry for the new flag. The type check fails until it exists (DECISIONS 28).

## Tests

- **Service.** A synthetic Q2 statement is built inside the test from the sample's layout, with dates a quarter earlier and Q2 figures: NAV 3,150,000, contributions to date 3,000,000, distributions to date 667,500. Upload Q2, then Q3, and check:
  - Q3 NAV shows 3,150,000 with a change of +260,000;
  - after correcting Q2's NAV, Q3 shows the corrected value;
  - a Q2 NAV that differs from the Q3 opening balance raises `opening_balance_mismatch`;
  - with no Q2 on file, the list is empty.
- **Eval.** The two samples have no earlier quarter, so every list is empty, and the eval checks that.
- **Boundary.** The HTTP test adds the Q2-then-Q3 sequence. The browser test checks the "No previous quarter on file" line, and the Q2 line when Q2 is uploaded first.
- **Contract.** Both staleness checks prove the regenerated files match the new contract.

## Build order for the call

1. Contract: schemas and flag code, then `make gen` (about 10 min).
2. Service: lookup, change, opening-balance check, tests (about 25 min).
3. Desk: the line, the flag wording, fixtures (about 15 min).
4. `make test` (about 3 min).

The whole change lands as one commit: spec, both sides and tests.
