# Historical workload snapshot

`phase2-redo-workload.sql` is copied verbatim from `67f6393:sql/workload.sql`.
It is retained for reproducibility of the November 25 measurements and corrected
Phase 2 report. Its revenue queries used the old line-total interpretation.
The current application uses `sql/workload.sql`, corrected on December 8 after
the user confirmed that the recorded price is a unit price.

Historical report generation compares the measurement manifest's statements to
this independent SQL snapshot, and still checks unchanged tuned Q03/Q05 against
`sql/workload-after.sql`. Do not execute this archive as current revenue logic.
