"""Small, explicit Cloud diagnostics. No credentials or user questions are returned."""
from agent.auth import ADCClient, cloud_json
from agent.host import Vertex
from .queries import workload

BASELINE = "phase-3 / 6d00842"


def check(project):
    client = ADCClient(project, 100_000_000)
    checks = []
    try:
        dataset = client.request("/datasets/cmpe138_project")
        if dataset.get("location") != "US":
            raise RuntimeError("The dataset must be in US for this application's jobs")
        estimate = client.query(workload()["Q02"]["sql"], {"category": "Toys", "budget": 10}, dry_run=True)
        checks.append({"service": "BigQuery", "ok": True,
                       "detail": f"Dataset reachable in US; Q02 dry run estimates {estimate['estimate_bytes']:,} bytes. No query executed."})
    except Exception as exc:
        checks.append({"service": "BigQuery", "ok": False, "detail": str(exc)})
    try:
        vertex = Vertex(project)
        response = cloud_json(vertex.client, vertex.url, {
            "contents": [{"role": "user", "parts": [{"text": "Reply only with OK."}]}],
            "generationConfig": {"temperature": 0, "maxOutputTokens": 64,
                                 "thinkingConfig": {"thinkingLevel": "LOW"}}})
        content = response.get("candidates", [{}])[0].get("content", {})
        reply = "".join(p.get("text", "") for p in content.get("parts", [])).strip()
        if not reply:
            raise RuntimeError("Vertex returned no text; inspect model access and retry")
        checks.append({"service": "Vertex AI", "ok": True,
                       "detail": "Gemini 3.8 Flash responded at the global endpoint using ADC in this project.",
                       "model_reply": reply, "usage": response.get("usageMetadata", {})})
    except Exception as exc:
        checks.append({"service": "Vertex AI", "ok": False, "detail": str(exc)})
    return {"project": project, "baseline_reference": BASELINE,
            "authentication": "Application Default Credentials", "checks": checks,
            "ok": all(c["ok"] for c in checks)}
