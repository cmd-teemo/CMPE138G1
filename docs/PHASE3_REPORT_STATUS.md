# Phase 3 retrospective: evidence and remaining review

Prepared December 8, 2026. Report/agent release: `phase-3-report`, on
`codex/phase3-requirements`. Final report:
[phase3-report.pdf](../output/pdf/phase3-report.pdf). Editable text:
[PHASE3_REPORT.md](PHASE3_REPORT.md). The older technical-report PDF filename
now contains the same revised retrospective for compatibility.

The supplied Design retrospective rubric is the source of the A-F/G criteria;
its instructions are not treated as authorization to submit or message anyone.
The team chose corrected `phase-2-redo` (`67f6393`) as its subject. There is no
`phase-2` tag. The preserved demo tag `phase-3` points to `6d00842`.

| Part | Completed in this revision | Remaining limitation |
|---|---|---|
| A | One-page Chen ER diagram: all eight entities, attributes, identifiers, roles, cardinality and participation | Exact November 24 classroom slides were not supplied; verify symbol conventions |
| B | Domain FD basis, every candidate key by closure/minimality, all six non-key checks, rejected candidates | Team review of the explicit URI alias import invariant |
| C | Every table classified, nested/physical structure separated from scalar projection | No blanket 1NF/BCNF claim for arrays |
| D | Two-step image normalization/BCNF split; losslessness, dependency preservation, workload price and defended decision | Existing workload has no image reads; G2 scope noted below |
| E | Optimistic edit/lost update/snapshot isolation reasoning using current BigQuery docs | ABA/revision-token limit stated |
| F | One-page system diagram with names/locations; responsibilities; historical AI paragraph retained and current assistance added | Team final review of ownership/disclosure |
| G1 | Real Gemini 3.8 Flash -> MCP -> Q02 transcript through Vertex/ADC in dataset project | One live prompt, no relevance benchmark; next-day billing/credit check pending |
| G2 | Built 3 tables beside originals; full-row multiset proof; 3 uncached runs/design; storage and time/byte results | Q13 is a new probe; no Phase 2 query reads images, so the rubric's affected-workload comparison is vacuous; full credit is not guaranteed |
| G3 | Two simultaneous real application edits, both IDs/returns, stale serial comparison, exact restore verified | One product-edit case, not a proof for every operation |
| G4 | Mapping program executed: 8 entities -> 15 relational schemas; differences/workload choices recorded | Schema mapping output, not 15 populated Cloud tables |
| G5 | One 36-output check script; isolated duplicate caught; reset verified | Bad mutation is intentionally isolated from declared application keys |

## Findings that change earlier explanations

- `orders.customer_id` has **640,900 NULLs**. Its parent participation is optional;
  NULL is not an orphan. The source does not establish why the attribution is absent.
- `(order_id, product_id)` repeats in 25,857 groups; 19,386 groups have different
  unit prices. Keep `order_item_id` as the line identifier.
- The user confirmed **unit price**. Q08/Q09 now sum quantity times historical
  unit price; tests use multiple units and multiple prices for the same product.
  New three-run outputs are separate from immutable November 25 SQL/measurements.
- `subcategory -> category` fails as an unconditional grouped-column rule:
  all 205 subcategories are NULL and there are four categories. There are no
  populated subcategories with which to test a taxonomy rule on known values.
  City -> state fails in 2,215 groups.
- The inherited **25,535 item product orphans** remain visible. Pair-anchor and
  pair-related references each have **205 orphan rows**. The invalid product FK
  remains undeclared. The two declared FKs have zero orphans.
- Image reconstruction: **205 original / 205 rebuilt / 0 differing row groups**.
  Probe scans 74,391 -> 97,803 bytes; medians 279 -> 581 ms. Keep imported metadata.
- Concurrency: exactly one real edit committed; the other aborted on a concurrent
  table update; a later stale edit failed its assertion. Original fields restored.
- **32 automated tests pass**, including HTTP routes, actual MCP stdio handshake,
  fixed-query restrictions, grounding guard and unit-price semantics.

## Reproduce

The app and experiments use Python's standard library and `gcloud`; the report
builder additionally needs `reportlab` and `pypdf` in its authoring environment.
The PDF audit also uses `pdfplumber`.
Use ADC for the agent and experiments. Commands submit billed jobs except mapping
and PDF generation. A query cap is per job, not a budget for the whole experiment.

```bash
gcloud auth application-default login
python3 -m experiments.retrospective audit --project elated-lotus-508716-v7
python3 -m experiments.retrospective revenue --project elated-lotus-508716-v7 --output evidence/phase3-retrospective/revenue
python3 -m experiments.retrospective split --project elated-lotus-508716-v7 --output evidence/phase3-retrospective/split
python3 -m experiments.retrospective concurrency --project elated-lotus-508716-v7 --output evidence/phase3-retrospective/concurrency
python3 -m experiments.retrospective mapping --project elated-lotus-508716-v7 --output evidence/phase3-retrospective/mapping
python3 -m experiments.retrospective constraints --project elated-lotus-508716-v7 --output evidence/phase3-retrospective/constraints
python3 -m reports.phase3_retrospective
python3 -m reports.qa_phase3_retrospective
python3 -m unittest discover -v
```

The concurrency experiment briefly changes product 102; run it while no one
else edits/resets. The script uses the app's guarded transaction and restores
the original values. The constraint fixture changes only `p3_check_products`.
Split tables remain beside the original as required evidence.

## Still required

1. Confirm the classroom ER notation, named responsibilities, URI import rule
   and the AI disclosure paragraph. No member contribution is invented.
2. After **December 9, 7:29 PM Pacific**, inspect Billing > Reports for this
   project/Vertex usage and education-credit attribution. The link to “Billing
   Account for Education” is verified; the $50 value came from the user, and a
   remaining balance/credited charge is unverified. Stop if it is not covered.
3. Submit the single `phase3-report.pdf` by December 10 at 11:59 PM Pacific.

The report/agent revision uses `phase-3-report`; keep the existing `phase-3`
demo tag intact. No Canvas upload or professor message is performed by publishing
the GitHub release tag.

The catalog-only live run completes the demonstration portion of G1. Automatic
approval review rejected a customer-history prompt because it would send a
customer-specific, history-derived result to Vertex; no such payload was sent.

## Design metrics where team input helps

These are improvement targets, not fabricated evidence or required additional
Cloud spending: label 10-20 representative questions with expected tools/arguments;
judge recommendation relevance for Precision@5; set response-time/concurrency and
cost-per-request targets; choose the acceptable lag after order/category changes.
Only then can a meaningful routing/quality/p95/freshness evaluation be designed.
