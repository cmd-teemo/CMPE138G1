# Fixed-query MCP agent

## Web chat in the development app

The working development app includes an **Agent chat** tab. Start with
`python3 -m app --project elated-lotus-508716-v7` and open
<http://127.0.0.1:8000/#agent>. Chat streams actual MCP selection and query rows
before the final answer. It supports bounded follow-ups, query evidence for each
turn, bar charts, price/rating scatter plots, product inspection, CSV/SVG/JSON
exports and an independent Cloud connection check. Conversations stay in tab
memory; at most four previous exchanges (12,000 characters total including the
new question) can be submitted as context. New chat/reload clears the history.
The server serializes agent requests and closes each MCP subprocess when done.

The `phase-3-report` tag preserves the originally verified CLI/report release;
the development web integration is separate. [Connection troubleshooting and
the phase-3 baseline](../docs/CLOUD_CONNECTIONS.md).

## Command-line agent

The laptop host connects Gemini 3.8 Flash on Vertex AI to a local MCP stdio
server. Both Cloud services use `elated-lotus-508716-v7`; BigQuery is in US and
the verified model endpoint is global. Python 3.10+ and Google Cloud CLI are
required; no Python packages or API key are needed.

## Sign in and run

Use Application Default Credentials. The account needs Vertex AI access,
BigQuery job creation, and read permission on the dataset. The Vertex AI API
must be enabled and the project must have billing linked. This project was
verified as linked to **Billing Account for Education** on December 8, 2026;
the linked account name does not prove a remaining credit balance.

```bash
gcloud auth application-default login
gcloud auth application-default set-quota-project elated-lotus-508716-v7
python3 -m agent --project elated-lotus-508716-v7 --question 'Find in-stock Toys products costing at most 50 dollars.' --output evidence/phase3-retrospective/agent/catalog-rerun.json
```

The output shows the selected tool/arguments, visible database result, job ID,
estimate, actual/billed bytes, model answer, structured grounding check and
elapsed time. Saved JSON also contains the MCP handshake, tool list/call and
model responses/token usage. Tokens are never included.

Run only the MCP server for another compatible local MCP client:

```bash
python3 -m agent.mcp_server --project elated-lotus-508716-v7
```

Stdout is newline-delimited MCP JSON-RPC; normal logs must go to stderr. The
server implements MCP `2025-11-25` initialization/capability negotiation,
`ping`, `tools/list` and `tools/call`. It does not implement unrelated optional
MCP resources, prompts or tasks.

## Tools and bounds

| Tool | Team SQL | Required parameters |
|---|---|---|
| `catalog_by_budget` | Q02 | exact category string; budget from 0 through 10,000 |
| `recommend_from_history` | Q03-after | nonnegative INT64 customer_id |
| `frequently_bought_together` | Q05-after | nonnegative INT64 product_id |

All SQL comes from the repository workload; the model cannot supply SQL,
change a project/dataset/table, or invoke writes. Unknown/missing/extra
arguments fail before querying. String parameters are bound. The host executes
at most one tool call and at most two model turns per question. Missing IDs
should cause a clarification, never an inferred ID. Results are limited to
five rows without adding a SQL LIMIT or changing the original query's scan.
The server dry-runs each read, rejects estimates above 100,000,000 bytes,
and applies the same cap to execution; query cache is off.

The host checks structured `product_ids` against returned rows. This check
does not prove the accuracy of all prose or the usefulness of recommendations.
Tool/product text is data rather than instructions. The report uses a public
catalog-only transcript. Customer-history data was not transmitted to Vertex
in the verified run; that tool has local boundary tests and existing workload
evidence, not a live model transcript.

## Verified evidence and metrics

`evidence/phase3-retrospective/agent/catalog.json` records a real Vertex/MCP/Q02
run, not a mock: tool and arguments correct for 1/1 prompt, all five IDs
grounded, 75,421 processed bytes, 217 ms BigQuery execution, 13,522 ms overall,
1,206 model input tokens and 247 output tokens. The live transcript, exact
endpoint, SQL hash and job ID are included. Six local agent tests cover the
stdio boundary, invalid arguments/tools, SQL binding, cap and grounding guard.

There are no claims of p95 performance, production routing accuracy or user
relevance from this single sample. Team input needed for useful design targets:
10-20 labeled questions/parameters, product relevance judgments, latency and
concurrency targets, a request-cost budget, and allowed summary freshness lag.

First successful Vertex run was December 8 at 7:29 PM Pacific. The rubric calls
for **Billing > Reports at least one day later**, after December 9 at 7:29 PM,
to verify credit attribution and stop if it is not covered. Checked December 9
after that time: Vertex AI usage $0.03, other savings -$0.03, net $0.00. Which
credit supplied the savings was not separately verified. The user identified a $50 student credit; this is not a verified
remaining balance or a permission to spend all of it.
