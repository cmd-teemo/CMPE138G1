"""Bounded web requests reuse the real MCP/Vertex host, with no browser SQL."""
from agent.host import MCPClient, Vertex, run


class AgentBusy(RuntimeError):
    pass


def validate(data):
    if not isinstance(data, dict) or set(data) - {"question", "history"}:
        raise ValueError("Supply a question and optional chat history")
    question = data.get("question")
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 2000:
        raise ValueError("Enter a question between 1 and 2,000 characters")
    history = data.get("history", [])
    if not isinstance(history, list) or len(history) > 4:
        raise ValueError("Chat context is limited to four previous exchanges")
    clean = []
    for exchange in history:
        if not isinstance(exchange, dict) or set(exchange) != {"question", "answer"}:
            raise ValueError("Each previous exchange needs question and answer text")
        for key in ("question", "answer"):
            if not isinstance(exchange[key], str) or not 1 <= len(exchange[key].strip()) <= 2000:
                raise ValueError("Previous questions and answers must contain 1 to 2,000 characters")
        clean.append({k: v.strip() for k, v in exchange.items()})
    if sum(len(v) for x in clean for v in x.values()) + len(question) > 12000:
        raise ValueError("Chat context is too long; start a new chat")
    return question.strip(), clean


def chat(project, data, *, emit=None):
    question, history = validate(data)
    mcp = MCPClient(project)
    try:
        return run(project, question, Vertex(project), mcp, history=history, emit=emit)
    finally:
        mcp.close()
