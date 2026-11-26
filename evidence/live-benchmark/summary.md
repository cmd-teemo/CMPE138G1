# Measured workload

Cache disabled. All write samples rolled back; COMMIT overhead excluded.

| ID | Calls/day | Before bytes | After bytes | Before median ms | After median ms |
|---|---:|---:|---:|---:|---:|
| Q01 | 100 | 186,507,434 | 186,507,434 | 225 | 213 |
| Q02 | 1500 | 75,421 | 75,421 | 187 | 211 |
| Q03 | 500 | 95,138,341 | 25,402,504 | 213 | 342 |
| Q04 | 100 | 6,350 | 6,350 | 145 | 176 |
| Q05 | 1000 | 69,084,712 | 1,026,472 | 332 | 175 |
| Q06 | 250 | 129,615,032 | 129,615,032 | 405 | 3077 |
| Q07 | 12 | 69,084,712 | 69,084,712 | 363 | 531 |
| Q08 | 4 | 69,075,616 | 69,075,616 | 176 | 183 |
| Q09A | 4 | 169,267,376 | 169,267,376 | 394 | 232 |
| Q09B | 10 | 169,265,160 | 169,265,160 | 250 | 616 |
| Q10A | 2 | 172,679,400 | 172,679,400 | 2979 | 2359 |
| Q10B | 2 | 84,174,995 | 84,174,995 | 4117 | 1887 |
| Q10C | 0.2 | 38,226,855 | 38,226,855 | 1527 | 1691 |
| Q11 | 10 | 3,703,390 | 3,703,390 | 1020 | 1109 |
| Q12 | 1 | 0 | 0 | 1398 | 803 |

Before: 171,855,578,573.0 processed bytes/day.
After application calls: 68,929,420,073.0 processed bytes/day.
Two full refreshes once daily: 164,140,176 processed bytes/day.
After total: 69,093,560,249.0 processed bytes/day.
Initial construction: 164,140,176 processed bytes (one-time).

Q03 and Q05 have three samples per design; other medians are single observations.
Do not count an initial build and a refresh that did not both happen on day one.
Processed-byte totals are not dollar spending. Read project spend in Cloud Billing.

## Q05 execution evidence

- before: [Open job](https://console.cloud.google.com/bigquery?project=elated-lotus-508716-v7&j=bq:US:cmpe138_8fa79cd863e34b06936c99be92961937&page=queryresults); save its Execution graph screenshot for the report.
- after: [Open job](https://console.cloud.google.com/bigquery?project=elated-lotus-508716-v7&j=bq:US:cmpe138_479259a9383947e39da387a516cd3d7e&page=queryresults); save its Execution graph screenshot for the report.
