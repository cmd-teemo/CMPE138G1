# Part C corrections: the three charged deductions

The corrected full report is `output/pdf/CMPE138-Phase2-PartC-corrected.pdf`.
Part C now occupies PDF pages 14-28. The original uploaded PDF is unchanged.

| Deduction | Fix in the replacement | PDF pages |
|---|---|---|
| Step 2: -1 | Standalone dry-run estimates for Q10A, Q10B, Q10C, Q11 and Q12; actual and billed bytes kept distinct. | 15 |
| Step 5: -8 | Measured after bytes for every statement, frequencies and after daily products, separately measured refreshes, initial build cost, and a fully numeric before/after model including writes. | 18-19 |
| Step 6: -19 | Uncached before/after table for all 15 statements; three runs and medians for Q03/Q05 on each design; actual Q05 before/after execution graphs with observed operator, row and slot-time changes. | 20-23 |

The corrected analysis addresses the evidence behind 28 deducted points; the
instructor determines any restored grade. The original workload frequencies are
retained. Steps 3/4 were updated only as needed for the newly measured baseline
and coherent after comparison. No extra-credit item was pursued.

The numerical baseline is **171,855,578,573.0 bytes/day**. After measured daily
refreshes it is **69,093,560,249.0 bytes/day**, a **59.80%** reduction in the modeled
processed bytes. This is not a billing-dollar total. The new measurements are
not mixed with the old report's 171,092,843,198.6-byte historical baseline.

Q03's scan reduction is measured, but its median became slower: **213 to 342 ms**.
Q05's median improved from **332 to 175 ms**. Both screenshots are R1 jobs and
their individual times differ from the medians; the report explicitly explains
that distinction. Both Q05 plans have one fused stage and zero shuffle, so no
stage-count or shuffle reduction is invented.

All 42 samples are checked against the saved CSV/manifest and the exact current
SQL before report generation. All values are based on the November 25 run in
`elated-lotus-508716-v7.cmpe138_project`. The SQL/evidence baseline remains the
existing `phase-3` commit `99d9c54`.

## What this scoped edit does not change

The user requested Part C only. Original pages 1-12 and Parts D/E are preserved;
the shared Part B/C boundary page is reflowed to retain its seven frequency rows.
The old Part B statements and Part D answers still require alignment with these
new measurements before submitting the whole report. The measured baseline SQL
is printed in the new Part C appendix to make that replacement unambiguous.

Other charged items in Parts A/B/D/E remain outside this Part C edit. No new
commit, push, `phase-2-redo` tag or Canvas message was created. The existing
`phase-3` tag was not moved.

Editable Part C text is in `docs/PART_C_CORRECTED.md`; the reproducible generator
and validation instructions are in `reports/README.md`.
# Current integrated report

The later `output/pdf/CMPE138-Phase2-Revised.pdf` incorporates this corrected
Part C and also replaces Parts A, B, D and E. See `docs/PHASE2_REDO_STATUS.md`
for its current page map. The details above describe the earlier C-only artifact.
