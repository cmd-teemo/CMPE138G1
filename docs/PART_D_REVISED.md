# Part D. What the numbers say

## D1. Which statement dominated before and after?

Before tuning, Q05 contributes 69,084,712,000 of 171,855,578,573.0 processed bytes/day (**40.20%**); Q03 follows at 27.68%. This is consistent with their assumed 1,000 and 500 calls/day repeatedly joining historical purchases. Q06 contributes 32,403,758,000 bytes/day, **18.86% (18.9% to one decimal)**. After replacing Q03/Q05 historical work with summary lookups, Q06 dominates at **46.90%** of the 69,093,560,249.0-byte recurring daily total, including refresh. Its bytes did not grow; the denominator shrank. Q01 is the largest per-call scan (186,507,434 bytes) but is only fourth per day at 100 calls. The measured processing reduction is 59.80%; Q03's slower median (213 -> 342 ms) prevents claiming both rewrites improved latency.

## D2. Where was the estimate furthest from measurement?

The largest standalone dry-run versus actual processed-byte gap on either design is Q10C: 38,239,270 estimated versus 38,226,855 measured, a **12,415-byte gap (about 0.0325% of the measured value)**. The estimate was taken outside the transaction; the actual DELETE was measured as a child job after inserting the controlled unreferenced fixture. The records establish the gap but do not isolate the optimizer's internal cause, so we retain both values. All other saved standalone estimates equal their actual processed bytes. Billing is a different comparison: Q02 processes 75,421 but bills 10,485,760 bytes (139.03x), while Q04 processes 6,350 but bills 10,485,760 (1,651.30x). BigQuery's minimum billing and rounding explain why billed bytes can greatly exceed small scans; this is not an estimation error. [D-ref 1]

## D3. Which assumption could be wrong, and how would we check it?

Q05's assumed 1,000 calls/day comes from 500 daily customers viewing two relevant pages. At baseline costs it exceeds Q03 only above 47,569,170,500 / 69,084,712 = 688.56 calls/day (689 integer calls), and Q06 only above 469.04 calls/day (470 integer calls). We would record successful user requests per operation and Pacific calendar day, then compare them with project-wide region-us INFORMATION_SCHEMA.JOBS labels (application=cmpe138_phase3; operation=q05, etc.) over a representative week. A SCRIPT parent is one logical request; cost accounting sums its children and excludes the parent to avoid double counting. Benchmark, refresh, seed/reset and failed/retried traffic must be separated from user calls. JOBS_BY_USER alone misses teammates' jobs. Historical orders/day do not measure recommendation requests. Replacing the frequency assumptions with observed calls can change the tuning priority and the value of a daily refresh. [D-ref 2]

[D-ref 1] [BigQuery pricing: processed/billed bytes, rounding and minimums](https://cloud.google.com/bigquery/pricing).
[D-ref 2] [BigQuery JOBS: project scope, labels and SCRIPT parent/child accounting](https://docs.cloud.google.com/bigquery/docs/information-schema-jobs).
