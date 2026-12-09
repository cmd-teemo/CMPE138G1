"""The model selects these tools; it never supplies or constructs SQL."""
import hashlib
import json
import math

from app.queries import workload

TOOLS = [
    {"name": "recommend_from_history", "description": (
        "Q03: recommend up to five not-yet-purchased products in categories previously "
        "purchased by customer_id; rank by catalog rating then price. No recency or ML personalization."),
     "inputSchema": {"type": "object", "properties": {
         "customer_id": {"type": "integer", "minimum": 0}},
         "required": ["customer_id"], "additionalProperties": False}},
    {"name": "frequently_bought_together", "description": (
        "Q05: return up to five products most often in the same historical order as product_id. "
        "Counts are distinct co-purchase orders, not a causal recommendation or similarity score."),
     "inputSchema": {"type": "object", "properties": {
         "product_id": {"type": "integer", "minimum": 0}},
         "required": ["product_id"], "additionalProperties": False}},
    {"name": "catalog_by_budget", "description": (
        "Q02: find up to five in-stock products in an exact category with price at most budget. "
        "Rank by catalog rating then price. Category examples include Toys."),
     "inputSchema": {"type": "object", "properties": {
         "category": {"type": "string", "minLength": 1, "maxLength": 80},
         "budget": {"type": "number", "minimum": 0, "maximum": 10000}},
         "required": ["category", "budget"], "additionalProperties": False}},
]
for tool in TOOLS:
    tool["annotations"] = {"readOnlyHint": True, "destructiveHint": False,
                           "idempotentHint": True, "openWorldHint": False}
QUERIES = {"recommend_from_history": "Q03", "frequently_bought_together": "Q05",
           "catalog_by_budget": "Q02"}


def validate(name, arguments):
    tool = next((t for t in TOOLS if t["name"] == name), None)
    if tool is None:
        raise ValueError("Unknown tool; only the three read tools are allowed")
    schema = tool["inputSchema"]
    if not isinstance(arguments, dict) or set(arguments) != set(schema["required"]):
        raise ValueError("Supply exactly the tool's named, required arguments")
    for key, value in arguments.items():
        rule = schema["properties"][key]
        kind = rule["type"]
        if kind == "string":
            if not isinstance(value, str) or not value.strip() or not 1 <= len(value) <= 80:
                raise ValueError(f"{key} must contain 1 to 80 characters")
        else:
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError(f"{key} must be a finite number")
            if kind == "integer" and (int(value) != value or value > 2**63 - 1):
                raise ValueError(f"{key} must be an INT64")
            if value < rule.get("minimum", 0) or value > rule.get("maximum", 2**63 - 1):
                raise ValueError(f"{key} is outside the accepted range")
    return {k: int(v) if k.endswith("_id") else v for k, v in arguments.items()}


def call(client, name, arguments):
    values = validate(name, arguments)
    query_id = QUERIES[name]
    sql = workload("after")[query_id]["sql"]
    estimate = client.query(sql, values, dry_run=True)
    if estimate["estimate_bytes"] > client.maximum_bytes:
        raise ValueError("Dry-run estimate exceeds the server's byte cap")
    result = client.query(sql, values, max_rows=5, label="agent_" + query_id.lower())
    payload = {"tool": name, "query_id": query_id, "parameters": values,
               "sql_sha256": hashlib.sha256(sql.encode()).hexdigest(),
               "estimate_bytes": estimate["estimate_bytes"],
               **{k: result[k] for k in ("job_id", "project", "location", "bytes_processed",
                                        "bytes_billed", "elapsed_ms", "cache_hit", "rows",
                                        "total_rows", "truncated")},
               "limitations": "Seeded historical snapshot; summary freshness requires explicit refresh. "
                               "Output is limited to five rows; rankings are fixed SQL heuristics."}
    return {"content": [{"type": "text", "text": json.dumps(payload)}],
            "structuredContent": payload, "isError": False}
