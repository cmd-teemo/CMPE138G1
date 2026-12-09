"""Keep historical measurement SQL independent of current revenue-query repairs."""
from app.queries import blocks


def workload(design="before"):
    if design not in ("before", "after"):
        raise ValueError("Design must be before or after")
    result = blocks("archive/phase2-redo-workload.sql")
    if design == "after":
        result.update(blocks("workload-after.sql"))
    return result
