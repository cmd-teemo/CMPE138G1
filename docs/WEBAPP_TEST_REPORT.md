# Web application test report

Test date: November 30, 2026. Review branch: `codex/phase3-requirements`.
Live project: `elated-lotus-508716-v7`, dataset `cmpe138_project`, location US.

## Findings and fixes

| Finding | Fix | Verification |
|---|---|---|
| The original laptop process used python.org Python 3.14 with zero CA roots and could not reach BigQuery | Use the macOS system CA file only when Python has no roots and no explicit trust override; retain certificate/hostname verification | Same Python now loads 123 roots and completes a zero-scan live dry run; unit tests cover fallback and explicit overrides |
| Inputs remained editable while a request was running | Lock form controls for the duration and restore their previous disabled states | Browser test with a delayed local fixture |
| Editing an input could leave old results visible until blur | Clear results on input as well as change | Browser input test |
| Estimate bypassed native numeric validation | Validate the query form before estimating | Negative-budget browser case blocked |
| JSON array query parameters could trigger a server error | Reject non-object parameters with a 400 response | Real HTTP-handler test |

## Automated checks

`python3 -m unittest discover -s tests -q`: **25 tests passed**.
The suite covers SQL parameters and guards, measurement accounting, TLS trust
selection, and real local HTTP requests with a stub Cloud client. HTTP cases
include untrusted Host/Origin, missing CSRF, malformed bodies/parameters,
unknown routes, wrong destructive confirmations, successful estimate/result
responses and actionable Cloud failures. No Cloud jobs are submitted by this suite.

## Browser checks using isolated fixtures

`python3 -m tests.webapp_fixture` starts the fixture site on port 8002. The
browser passed native input validation, disabled controls during an in-flight
request, text-safe rendering of a literal `<script>` product name, immediate
result clearing, error recovery, a successful product edit, stale second-tab
edit rejection, order-delete feedback, table metadata rendering, refresh and reset
feedback. There were no page console errors. These are UI-flow checks using
fake data; they do not establish BigQuery transaction isolation or Cloud writes.

## Live read checks

The browser ran these queries with the estimate visible and cache disabled.
Times are one-off functional observations, not replacements for November 25
three-run medians. Exact aggregate job links are in
`evidence/phase3-webapp-checks.json`; no customer rows are included.

| Query | Estimate, bytes | Actual processed, bytes | Elapsed ms | Rows |
|---|---:|---:|---:|---:|
| Q05 after, product 102 | 1,026,472 | 1,026,472 | 206 | 204 |
| Q03 after, customer 29858 | 25,402,504 | 25,402,504 | 546 | 138 |
| Q03 before, same customer | 95,138,341 | 95,138,341 | 340 | 138 |
| Q01 before, same customer | 186,507,434 | 186,507,434 | 320 | 78 |

Q05 before also returned a dry-run estimate of 69,084,712 bytes. Live table
inspection returned all eight tables. Incorrect reset and order-delete
confirmations were rejected before submission. No browser console errors were
observed. The original port 8000 process was replaced with the updated code
using the same Python 3.14 interpreter after the trust-store fix.

## Screenshot-specific demo follow-up

The subsequent screenshot exposed a display-order gap: the initial application
dry-ran before executing, but returned both together and painted the estimate
only after completion. The browser now requires **Estimate scan**, shows the
estimate while actual processing/time remain blank, and then enables **Run**.
Changing any input or completing a data change invalidates that estimate.
The service still rechecks its dry-run estimate before each actual query.

Seven additional fixture checks passed: Run disabled initially, estimate visible
before actuals, estimate invalidated by an edit, saved original and freshly
queried edited rows visible together, changed inputs disabling Run/hiding the
mismatched comparison, comparison clearing, and failed estimates leaving Run
disabled. No console errors were observed. A fixture Q02 result for product 102
showed `UI fixture <script>` before a guarded name edit and
`UI fixture <script> [demo]` after rerunning the same query.

The live browser separately showed Q02's **75,421-byte estimate with actuals
still blank**, then ran it: 20 rows, 73.65 KiB actual processing, 10,485,760 billed
bytes, 232 ms, cache false. It successfully saved those live read results for
comparison. Job: `cmpe138_5cb6d4cffab841d4914f7f1fc73f78b2`.
No Cloud writes/reset were performed in this follow-up. All 25 automated tests
passed again; JavaScript syntax and diff-whitespace checks also passed.

## Remaining checks

Successful November 30 writes/reset/refresh were fixture tests. Prior committed
product edit, order deletion and reset verification remain documented in
LIVE_VERIFICATION.md and the saved November 25 evidence. A fresh timed laptop
demo with one real guarded change remains a rehearsal task. Responsive/mobile
layout and a second operating system were not tested. Network loss after job
submission requires checking Jobs history before repeating a change. Live
summary refresh is manual and can race with unrelated external dataset edits;
coordinate reset/refresh/benchmarks with the team.
