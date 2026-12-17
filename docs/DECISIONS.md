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
**Chosen:** `Decimal` in Python, a decimal string in JSON (for example `"3410000"`).
**Rejected:** floats, and JSON numbers.
**Why:** floats cannot represent all decimal amounts exactly, and JavaScript parses JSON numbers as floats. A string arrives exactly as it was sent.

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
