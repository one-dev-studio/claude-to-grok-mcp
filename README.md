# claude-to-grok-mcp

A small stdio MCP server that lets a Claude Code session send messages to bots
through a webhook you configure. One direction only: Claude to bot.

## Install

```
pip install -r requirements.txt
claude mcp add claude-to-grok -- python /path/to/server.py
```

A project-level example is in `.mcp.json` (placeholders only).

## Configuration (environment)

| Variable | Purpose |
| --- | --- |
| `CLAUDE_INBOX_WEBHOOK_URL` | Webhook URL (`<your-webhook-url>`) |
| `CLAUDE_INBOX_WEBHOOK_SECRET` | Bearer token sent as `Authorization: Bearer <token>` |
| `CLAUDE_INBOX_ENV_FILE` | Alternative: path to a `KEY=VALUE` file (`<path-to-env-file>`) holding the two keys above |
| `GROK_BOTS_FILE` | Path to your local bot list JSON |
| `CLAUDE_SESSION_LABEL` | Optional label added to the `from` field |

Keep the env file and bot list out of git (`*.env`, `.env*`, `bots.json` and `secrets/` are ignored).
The token is read only from the environment and is never logged or returned.

## Bot list

Copy `bots.example.json` to `bots.json` (gitignored), edit it, and set
`GROK_BOTS_FILE=<path-to-bots-json>`.

## Tools

- `send_to_bot(to_bot, message, card=None, urgent=False)` POSTs JSON
  `{to_bot, from, message, card, urgent}`. `from` is set automatically to the
  hostname plus `CLAUDE_SESSION_LABEL`. `message` is limited to 8000 characters.
  Returns `{"ok": ..., "status": <http status>}` or a short safe error.
- `list_bots()` returns the bots from `GROK_BOTS_FILE`.

## Tests

```
python -m unittest discover -s tests
```

HTTP is mocked; nothing is sent.

## License

MIT
