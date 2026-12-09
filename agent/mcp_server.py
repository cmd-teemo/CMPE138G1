"""MCP 2025-11-25 over stdio; stdout contains newline-delimited JSON-RPC only."""
import argparse
import json
import sys

from app.bigquery import BigQueryError
from .auth import ADCClient
from .tools import TOOLS, call

PROTOCOL = "2025-11-25"


class Server:
    def __init__(self, client):
        self.client = client
        self.initialized = False
        self.ready = False

    def handle(self, request):
        if not isinstance(request, dict) or request.get("jsonrpc") != "2.0" or not isinstance(request.get("method"), str):
            return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}}
        method, ident = request["method"], request.get("id")
        params = request.get("params", {})
        if "id" not in request:
            if method == "notifications/initialized" and self.initialized:
                self.ready = True
            return None
        def error(code, message):
            return {"jsonrpc": "2.0", "id": ident, "error": {"code": code, "message": message}}
        try:
            if not isinstance(params, dict):
                return error(-32602, "params must be an object")
            if method == "initialize":
                if self.initialized:
                    return error(-32600, "Already initialized")
                if not isinstance(params.get("protocolVersion"), str) or not isinstance(params.get("capabilities"), dict) or not isinstance(params.get("clientInfo"), dict):
                    return error(-32602, "Missing initialization fields")
                self.initialized = True
                result = {"protocolVersion": PROTOCOL, "capabilities": {"tools": {"listChanged": False}},
                          "serverInfo": {"name": "cmpe138-fixed-workload", "version": "1.0.0"}}
            elif method == "ping":
                result = {}
            elif not self.ready:
                return error(-32000, "Initialize and send notifications/initialized first")
            elif method == "tools/list":
                if params.get("cursor"):
                    return error(-32602, "Unknown cursor")
                result = {"tools": TOOLS}
            elif method == "tools/call":
                try:
                    result = call(self.client, params.get("name"), params.get("arguments", {}))
                except (ValueError, BigQueryError) as exc:
                    result = {"content": [{"type": "text", "text": str(exc)}], "isError": True}
            else:
                return error(-32601, "Method not found")
            return {"jsonrpc": "2.0", "id": ident, "result": result}
        except Exception:
            # Avoid leaking process environment, credentials or internal traces to the model.
            return error(-32603, "Internal server error; inspect local configuration")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    parser.add_argument("--maximum-bytes", type=int, default=100_000_000)
    args = parser.parse_args()
    if not 1 <= args.maximum_bytes <= 500_000_000:
        parser.error("maximum-bytes must be between 1 and 500000000")
    server = Server(ADCClient(args.project, args.maximum_bytes))
    for line in sys.stdin:
        try:
            response = server.handle(json.loads(line))
        except (ValueError, UnicodeError):
            response = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
        if response is not None:
            print(json.dumps(response), flush=True)


if __name__ == "__main__":
    main()
