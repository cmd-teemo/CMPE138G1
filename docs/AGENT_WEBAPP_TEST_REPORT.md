# Agent chat verification — December 8, 2026

Tested the development checkout on `codex/phase3-requirements` against
`elated-lotus-508716-v7.cmpe138_project` in US. The preserved demo baseline is
`phase-3` at `6d0084278186e31fa1fe2d67d4e2280b8a871a4a`; that release predates the
Vertex/MCP agent. The published `phase-3-report` release at `394573a` contains
the CLI agent. The web integration is on the `codex/phase3-requirements` branch;
both historical release tags are preserved.

## Live BigQuery and Vertex checks

The real application ran on port 8000 with ADC. The connection check passed both
services: dataset location US and Q02 dry run of 75,421 bytes; Vertex returned
`OK` using Gemini 3.8 Flash at the global endpoint. The dry run did not execute
Q02. See [the diagnostic response](../evidence/phase3-webapp-agent/connections.json)
and [connection history and troubleshooting](CLOUD_CONNECTIONS.md).

The three browser chat requests below executed real queries with caching off.
Each selected the expected fixed MCP tool and passed the structured product-ID
check against returned rows. This check covers IDs; it does not prove every
sentence or establish recommendation quality. All times are single observations.

| Browser request | Fixed tool / parameters | Preview / total rows | Estimated and processed bytes | Billed bytes | BigQuery ms | Whole request ms |
|---|---|---:|---:|---:|---:|---:|
| Toys costing at most $10 | `catalog_by_budget`, Toys / 10 | 5 / 16 | 75,421 | 10,485,760 | 201 | 60,179 |
| Follow-up: budget at most $5 | `catalog_by_budget`, Toys / 5 | 2 / 2 | 75,421 | 10,485,760 | 196 | 24,244 |
| Bought together with product 102 | `frequently_bought_together`, 102 | 5 / 204 | 1,026,472 | 20,971,520 | 442 | 10,545 |

Saved browser-exported transcripts and corresponding BigQuery job IDs:

- [Catalog](../evidence/phase3-webapp-agent/catalog.json):
  `cmpe138_95721f101b1449e9acc402aea7b2d43a`.
- [Follow-up](../evidence/phase3-webapp-agent/catalog-followup.json):
  `cmpe138_2eb2c099fc7e4b24b4d3a60bc9d8f48c`; context count 1 and budget 5
  confirm that the follow-up retained its category.
- [Co-purchase](../evidence/phase3-webapp-agent/copurchase.json):
  `cmpe138_b14f1c77eeb245c79c1c1ffaa62b94e1`. Product IDs 154, 148, 10, 172
  and 124 had shared-order counts 1,328, 1,327, 1,230, 1,226 and 1,222.

Timestamps in JSON are UTC on December 9, corresponding to the evening of
December 8 in Pacific time. No customer-specific history was sent in these
live requests. The co-purchase results contain aggregate product counts.

## Browser verification

The real app visibly streamed tool selection, then query rows, then its final
answer. Live co-purchase results rendered in a bar chart; table inspection
selected the same product in the chart. The BigQuery job link and complete
JSON transcript were available. No browser console errors were recorded.

Separate local fixtures tested additional UI cases. Fresh fixture servers show
**TEST FIXTURES ONLY** and are not live Cloud evidence. Verified:

- Bar price/rating/count choices, price-versus-rating scatter plot, grouped
  coincident points, product inspection and switching back to a prior turn.
- CSV, SVG and JSON downloads; exported fixture artifacts are excluded from the
  live evidence directory.
- Follow-up context, New chat, empty results and a streamed Vertex failure.
  Failed answers remain errors; earlier query rows remain inspectable.
- HTML-like product text rendered literally; no script executed.
- At a 390-pixel viewport, document width stayed 390 pixels. Tables scroll
  within their cards; controls remain usable. Temporary viewport override reset.
- Existing workload estimate and execution controls still worked in the fixture
  app after the chat integration. No reset or live data mutation was repeated.

## Automated checks

`python3 -m unittest discover -v` passed **42 tests**. New coverage includes
bounded/validated context; no browser-provided SQL, project or model overrides;
MCP cleanup; serialized requests and lock release; streamed event ordering;
partial-stream errors; validation and busy HTTP responses; CSRF/origin checks;
ADC preference and legacy workload fallback; and independent Cloud diagnostics
when Vertex fails. Cloud calls are mocked in unit tests. JavaScript syntax and
Python compilation checks passed.

## Current limits

- Whole-request latency varied from 10.5 to 60.2 seconds in this small sample.
  The first request's model/credential HTTP durations were 53,978 and 2,685 ms;
  they do not isolate model inference. A slow completed response is not evidence
  of failed connectivity or a larger BigQuery scan.
- Chat is a bounded interface to three read tools, not arbitrary SQL or data
  editing. It uses at most one tool and two model calls per question. Context
  contains at most four prior exchanges, subject to text limits, and clears on
  reload. Server-side chat persistence is not implemented.
- Charts summarize the maximum five returned preview rows. The catalog may
  return more query rows; the five-row preview does not reduce the query scan.
  Rankings follow fixed historical SQL heuristics, not model relevance scores.
- Customer-history recommendations have local tool tests and existing workload
  evidence; this update does not claim a live customer-history model test.
- Education-credit balance/charge attribution still needs the report's next-day
  billing review. Connectivity checks do not establish remaining credit.
- The historical Phase 3 report PDF, frozen benchmark evidence and release tags
  are unchanged by this webapp verification.
