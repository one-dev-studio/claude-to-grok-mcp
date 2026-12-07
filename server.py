"""claude-to-grok-mcp: stdio MCP server to send messages from Claude to a bot via a webhook.

One direction only (Claude -> bot). Configuration comes from the environment:
  CLAUDE_INBOX_WEBHOOK_URL, CLAUDE_INBOX_WEBHOOK_SECRET   or
  CLAUDE_INBOX_ENV_FILE  (path to a KEY=VALUE file holding those two keys)
  GROK_BOTS_FILE         (path to a local JSON bot list, see bots.example.json)
  CLAUDE_SESSION_LABEL   (optional, appended to the "from" field)
"""
import json
import os
import socket
import urllib.error
import urllib.request

MAX_MESSAGE_CHARS = 8000
TIMEOUT_SECONDS = 15


def _read_env_file(path):
    values = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            values[key.strip()] = val.strip().strip("'\"")
    return values


def load_config():
    """Return (url, secret) or raise ValueError with a safe message."""
    url = os.environ.get("CLAUDE_INBOX_WEBHOOK_URL")
    secret = os.environ.get("CLAUDE_INBOX_WEBHOOK_SECRET")
    env_file = os.environ.get("CLAUDE_INBOX_ENV_FILE")
    if (not url or not secret) and env_file:
        try:
            file_vals = _read_env_file(env_file)
        except OSError:
            raise ValueError("CLAUDE_INBOX_ENV_FILE could not be read")
        url = url or file_vals.get("CLAUDE_INBOX_WEBHOOK_URL")
        secret = secret or file_vals.get("CLAUDE_INBOX_WEBHOOK_SECRET")
    if not url or not secret:
        raise ValueError(
            "Webhook not configured: set CLAUDE_INBOX_WEBHOOK_URL and "
            "CLAUDE_INBOX_WEBHOOK_SECRET, or CLAUDE_INBOX_ENV_FILE"
        )
    return url, secret


def sender_label():
    label = os.environ.get("CLAUDE_SESSION_LABEL", "").strip()
    host = socket.gethostname()
    return f"{host} ({label})" if label else host


def _post(url, secret, payload):
    """POST JSON with a Bearer token. Returns the HTTP status code."""
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {secret}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp:
            return resp.status
    except urllib.error.HTTPError as exc:
        return exc.code


def send_to_bot_impl(to_bot, message, card=None, urgent=False):
    if not isinstance(to_bot, str) or not to_bot.strip():
        return {"ok": False, "error": "to_bot is required"}
    if not isinstance(message, str) or not message:
        return {"ok": False, "error": "message is required"}
    if len(message) > MAX_MESSAGE_CHARS:
        return {
            "ok": False,
            "error": f"message too long ({len(message)} > {MAX_MESSAGE_CHARS} characters)",
        }
    try:
        url, secret = load_config()
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}
    payload = {
        "to_bot": to_bot,
        "from": sender_label(),
        "message": message,
        "card": card,
        "urgent": bool(urgent),
    }
    try:
        status = _post(url, secret, payload)
    except Exception as exc:  # never echo str(exc): it may contain the URL
        return {"ok": False, "error": f"request failed ({type(exc).__name__})"}
    return {"ok": 200 <= status < 300, "status": status}


def list_bots_impl():
    path = os.environ.get("GROK_BOTS_FILE")
    if not path:
        return {"ok": False, "error": "GROK_BOTS_FILE is not set"}
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {"ok": False, "error": "GROK_BOTS_FILE could not be read as JSON"}
    bots = data.get("bots") if isinstance(data, dict) else data
    if not isinstance(bots, list):
        return {"ok": False, "error": "bot list must be a JSON list or {\"bots\": [...]}"}
    return {"ok": True, "bots": bots}


def build_server():
    try:
        from mcp.server.fastmcp import FastMCP  # mcp 1.x
    except ImportError:
        from mcp.server.mcpserver import MCPServer as FastMCP  # mcp 2.x

    mcp = FastMCP("claude-to-grok")

    @mcp.tool()
    def send_to_bot(to_bot: str, message: str, card: str | None = None, urgent: bool = False) -> str:
        """Send a message to a bot (by name or id) through the configured webhook."""
        return json.dumps(send_to_bot_impl(to_bot, message, card, urgent))

    @mcp.tool()
    def list_bots() -> str:
        """List the bots from the local file named by GROK_BOTS_FILE."""
        return json.dumps(list_bots_impl())

    return mcp


if __name__ == "__main__":
    build_server().run(transport="stdio")
