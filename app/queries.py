"""One workload shared by the application, CLI, and measurement runner."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
SQL = ROOT / "sql"
DEFAULTS = {
    "customer_id": ("INT64", 29858), "product_id": ("INT64", 102),
    "order_id": ("INT64", 722351), "category": ("STRING", "Toys"),
    "budget": ("FLOAT64", 50), "new_product_id": ("INT64", 123450001),
    "new_price": ("FLOAT64", 29.99), "new_name": ("STRING", "Demo Dog Bowl"),
    "new_description": ("STRING", "Phase 3 demonstration product"),
}
FREQUENCIES = dict(zip(
    ("Q01", "Q02", "Q03", "Q04", "Q05", "Q06", "Q07", "Q08", "Q09A", "Q09B",
     "Q10A", "Q10B", "Q10C", "Q11", "Q12"),
    (100, 1500, 500, 100, 1000, 250, 12, 4, 4, 10, 2, 2, 0.2, 10, 1)))
READS = tuple(k for k in FREQUENCIES if not k.startswith(("Q10", "Q11", "Q12")))


def blocks(filename):
    text = (SQL / filename).read_text()
    markers = list(re.finditer(r"^-- ([A-Z]+\d*[A-Z]*) \| (.+)$", text, re.M))
    return {m[1]: {"title": m[2], "sql": text[m.end():markers[i + 1].start()
            if i + 1 < len(markers) else len(text)].strip()}
            for i, m in enumerate(markers)}


def workload(design="before"):
    if design not in ("before", "after"):
        raise ValueError("Design must be before or after")
    result = blocks("workload.sql")
    if design == "after":
        result.update(blocks("workload-after.sql"))
    return result


def parameters(sql, values=None):
    values = values or {}
    result = []
    for name in sorted(set(re.findall(r"(?<!@)@([a-z_]+)", sql))):
        kind, default = DEFAULTS.get(name, ("STRING", None))
        value = values.get(name, default)
        if name.endswith("_id"):
            if isinstance(value, bool) or not re.fullmatch(r"\d+", str(value)):
                raise ValueError(f"{name} must be a nonnegative integer")
            value = int(value)
            if value > 2**63 - 1:
                raise ValueError(f"{name} exceeds INT64")
        elif name.endswith("price") or name == "budget":
            import math
            if value is not None:
                value = float(value)
                if not math.isfinite(value) or value < 0:
                    raise ValueError(f"{name} must be a finite nonnegative number")
            kind = "FLOAT64"
        if value is not None and kind == "STRING" and not isinstance(value, str):
            raise ValueError(f"{name} must be text")
        result.append({"name": name, "parameterType": {"type": kind},
                       "parameterValue": {"value": None if value is None else str(value)}})
    return result
