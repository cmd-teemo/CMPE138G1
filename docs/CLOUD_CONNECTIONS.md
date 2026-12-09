# Cloud connection reference and fixes

Baseline requested by the team: `phase-3`, commit
`6d0084278186e31fa1fe2d67d4e2280b8a871a4a`. This tag is preserved.
It supplies the local BigQuery REST client, verified TLS roots, explicit project,
US jobs and login fallback. The Vertex/MCP agent was added after that demo and
is present in `phase-3-report` (`394573a`). Web chat builds on that agent in the
development checkout; checking out `phase-3` alone does not add a Vertex agent.

## What occurred and what changed

| Observed issue | Resolution / current behavior |
|---|---|
| The regular gcloud account required interactive reauthentication, while ADC worked | The development workload client now prefers ADC, matching the agent. The baseline's regular-login fallback is retained for workload compatibility. |
| Regular `gcloud auth login` does not establish ADC for the agent | Setup and errors now point to `gcloud auth application-default login`. Both Cloud services are checked using ADC. |
| Vertex AI API was initially disabled | It was enabled in `elated-lotus-508716-v7` during agent setup. A live Vertex request now succeeds. No new IAM grants are made by the webapp. |
| An old Gemini 2.5 Flash request returned model-not-found/access error | The working agent uses `gemini-3.8-flash` at `global`. The older model was retired; see the [model lifecycle documentation](https://docs.cloud.google.com/gemini/platform/models/model-versions). |
| The public UI test instance could be mistaken for the live app | Fresh fixture instances now display a prominent **TEST FIXTURES ONLY** banner. Use port 8000 for the live project, not the fixture server. |
| Authentication/API errors could appear as a generic server failure | Streamed errors remain visible in chat. Authentication, API access, model/endpoint and network errors have actionable messages. Results already returned remain inspectable if the final model request fails. |

Google documents the separate [local ADC login](https://docs.cloud.google.com/docs/authentication/set-up-adc-local-dev-environment)
and lists Gemini 2.5 Flash's retirement date as October 20, 2026 in the model
lifecycle reference linked above. The earlier model failure did not by itself
establish its cause; the current model and endpoint have been verified live.

## Sign in and start

```bash
gcloud auth application-default login
gcloud auth application-default set-quota-project elated-lotus-508716-v7
python3 -m app --project elated-lotus-508716-v7
```

Open <http://127.0.0.1:8000/#agent> and choose **Check Cloud connections**.
This checks the US dataset and Q02 permissions using a dry run, and makes a small
Vertex `generateContent` request without a customer question or customer data.
It reports BigQuery and Vertex independently; no token, key or credential file
is returned to the browser. Then ask a catalog question for a full MCP read.

After backend Python changes, stop the old application process with Ctrl+C and
restart it. Refresh the page after frontend changes. A process from the older
tag cannot serve the new `/api/agent` and `/api/connections` routes just because
the files changed on disk. Use `--port 8001` if another application owns port 8000.

## Live checks, December 8, 2026

- Both CLI and browser connection checks succeeded using ADC in
  `elated-lotus-508716-v7`: US dataset reachable, Q02 estimate **75,421 bytes**,
  and a real Gemini 3.8 Flash response from Vertex.
- A real browser chat selected `catalog_by_budget(category="Toys", budget=10)`.
  It returned five preview products from 16 query rows, processed **75,421 bytes**,
  used no result cache, and verified the model's product IDs against those rows.
  BigQuery job: `cmpe138_95721f101b1449e9acc402aea7b2d43a`.
- This first browser question took **60,179 ms** overall: model/credential HTTP
  requests took **53,978 ms** and **2,685 ms**; BigQuery execution took **201 ms**.
  A completed, slow model request is not a failed connection, and the scan is not
  established as the cause. These durations include authentication/HTTP time;
  they do not isolate model inference. Later requests may differ.
- A follow-up retained the Toys category and changed the budget to $5; the tool
  returned two rows in **196 ms** of BigQuery time and **24,244 ms** overall.
- The Q05 co-purchase chat for product 102 completed in **10,545 ms** overall,
  including **442 ms** in BigQuery. Its estimate and processed count were both
  **1,026,472 bytes**, with no result cache. The five preview rows are graphed
  using their actual shared-order counts.

The [chat verification record](AGENT_WEBAPP_TEST_REPORT.md) links the saved live
transcripts separately from the historical report evidence.

The webapp keeps the tool/results visible while waiting for the final answer.
It does not automatically repeat uncertain Cloud requests or retry stale data
changes. Each question has at most one database tool call and two model calls.

## If a check fails

- **ADC unavailable/expired:** run the ADC login command above, then retry.
- **Vertex 403:** verify the API is enabled, billing is linked, and the ADC
  principal has Vertex AI access in this project.
- **Vertex 404:** confirm the configured model and endpoint; restarting the app
  picks up the current default model. Do not substitute an API key.
- **BigQuery permission/location error:** verify job permission, dataset access,
  project ID and US location. The diagnostic dry run does not execute Q02;
  the chat's real query is the end-to-end data-read check.
- **Network timeout:** check internet access and retry deliberately. The
  diagnostic separates the two services; the transcript separates query time
  from model-request time.

The next-day education-credit attribution check remains separate from connectivity.
The billing link was verified, but the remaining credit balance and final credited
charge were not. Follow the report's December 9 billing check instructions.
