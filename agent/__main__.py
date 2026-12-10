import argparse
import json
from pathlib import Path

from .host import MCPClient, Vertex, run


def main():
    parser = argparse.ArgumentParser(description="Ask Gemini a question through the fixed-query MCP server")
    parser.add_argument("--project", required=True)
    parser.add_argument("--question", required=True)
    parser.add_argument("--model", default="gemini-3.8-flash")
    parser.add_argument("--location", default="global")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    vertex = Vertex(args.project, args.model, args.location)
    mcp = MCPClient(args.project)
    try:
        result = run(args.project, args.question, vertex, mcp)
    except (RuntimeError, ValueError) as exc:
        result = {"status": "error", "project": args.project, "model_endpoint": vertex.url,
                  "question": args.question, "error": str(exc), "mcp_events": mcp.events}
    finally:
        mcp.close()
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k not in ("model_turns", "mcp_events")}, indent=2))
    raise SystemExit(0 if result["status"] == "complete" else 2)


if __name__ == "__main__":
    main()
