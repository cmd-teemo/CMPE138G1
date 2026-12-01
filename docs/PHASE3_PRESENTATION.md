# Phase 3 presentation outline

Demo: Tuesday, December 1, 2026, from 9:00 AM, ENG 337. Eight minutes plus two
minutes of individual questions. Nothing is uploaded for the demo. Report and
extra credit follow in finals week; prioritize a working, rehearsed laptop app.

The requirements call for a couple of PowerPoint slides and a live demo within
eight minutes. These two slide outlines are ready for the team's presentation
file. Sign in before the slot. Start the application with its documented command
from a clean terminal on screen; the timer starts when the team is called.

## Slide 1 Application and data

**Cymbal Pets workload analysis**

- Staff inspect purchase history, catalog data and recommendation candidates.
- Six copied base tables preserve 6,354,404 rows; two summaries store product
  pairs and customer purchasing profiles.
- The app shows a live estimate before each query, actual scan/time, and an
  Execution graph link; writes use guarded transactions.

Visual: use the existing eight-table ER diagram and briefly identify the
customers/orders/order_items keys. Do not describe the conditional product FK
as declared or the profile arrays as classical scalar 1NF.

## Slide 2 Measured effect and limits

| Target | Before bytes | After bytes | Before median ms | After median ms |
|---|---:|---:|---:|---:|
| Q03 | 95,138,341 | 25,402,504 | 213 | 342 |
| Q05 | 69,084,712 | 1,026,472 | 332 | 175 |

**Modeled recurring processing:** 171.856 to 69.094 GB/day, including one daily
refresh of each summary, a 59.80% reduction. These are decimal GB and assumed
traffic frequencies. The result demonstrates lower processing, with mixed
latency. Q03 did not become faster; recommendation relevance was not evaluated.

Source: November 25 uncached measurements in `evidence/live-benchmark/`.

## Eight-minute run of show

| Time | Activity |
|---|---|
| 0:00-0:20 | Leo: show `python3 -m app --project elated-lotus-508716-v7` from a clean terminal and open the app. |
| 0:20-1:00 | Timothy: Slide 1, users/problem and schema keys. |
| 1:00-2:00 | Timothy: perform the live reset and finish with row-count checks on screen. Reserve the actual reset duration measured at rehearsal. |
| 2:00-3:10 | Jonathan: Q05 after, product 102. Estimate, read it on screen, then run; relate it to the baseline in Slide 2. |
| 3:10-4:10 | Jonathan: Q02 Before, Toys, $50. Estimate then run; answer the catalog question and keep the result for comparison. |
| 4:10-5:40 | Leo: load a product ID shown by Q02, append ` [demo]` to its name, and save through Manage data. Keep the original name for restoration afterward. |
| 5:40-6:40 | Leo: same Q02 inputs/design, new estimate then rerun. Show original and changed name for the same product ID in Before and after. |
| 6:40-8:00 | Yashas: Slide 2, measured savings, mixed latency, freshness, concurrent-edit protection and lessons. |

These are suggested speaking parts, not authorship claims. The sequence has two
different workload IDs and three live workload runs, including the query after
the change. Every run has an estimate visible before execution. A saved earlier
check is not a replacement for the live reset. The app currently performs a full
source-copy reset; it has no faster restore mode. Adjust the slide time if the
measured reset takes longer than the allocated minute.

Rehearse once from a clean terminal with a clock running. Bring the laptop's
projector adapter and prepare a phone hotspot. Sign in before the slot; network
access to BigQuery is required. Check the course's posted order before December 1.

Before the slot, also rehearse the second application change: remove an incorrect
order and its items through Manage data, then restore with reset. It is proposal
question 10; the timed product edit is question 11. Both must work, but the
rubric requires showing one change during the eight-minute demo.

The instructor's later announcement selects a different individual for each
schema, numbers and concurrent-change question. Every member rehearses all
three; the slide speaker order does not determine defense assignments. In this
four-person team, one question is repeated about a different table or query.
Each member answers alone for roughly 30 seconds, with no AI or teammate help.
