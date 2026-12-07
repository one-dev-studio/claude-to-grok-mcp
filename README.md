# claude-to-grok-mcp

A small stdio MCP server that lets a Claude Code session send messages to bots
through a webhook you configure. One direction only: Claude to bot.

It works with any receiver that accepts a JSON POST with a Bearer token. The
`GROK_` prefix in one setting name is historical and does not tie it to a provider.

Requires Python 3.10 or newer.

## Install

```
pip install -r requirements.txt
claude mcp add claude-to-grok \
  -e CLAUDE_INBOX_ENV_FILE=/path/to/webhook.env \
  -e GROK_BOTS_FILE=/path/to/bots.json \
  -- python /path/to/server.py
```

Remove it with `claude mcp remove claude-to-grok`.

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

## What the receiver gets

```
POST <your-webhook-url>
Authorization: Bearer <token>
Content-Type: application/json

{"to_bot": "Ops Bot", "from": "my-host (my-label)", "message": "...", "card": null, "urgent": false}
```

The receiver routes on `to_bot`. Any 2xx status counts as success. The request
times out after 15 seconds and is not retried.

## Security

- Use an `https://` URL. The server does not enforce it.
- Keep the env file readable by you only (`chmod 600`).
- Use the final webhook URL. Redirects are followed, the token goes with them, and
  a redirected request can lose its body while still reporting success.
- Everything in `message` and `card` leaves your machine, as does your hostname in `from`.
  Do not send secrets or private data.
- `to_bot` is not checked against the bot list. The receiver must reject unknown bots
  and treat message text as untrusted input.
- To switch sending off, remove the server or unset the webhook settings.

## Troubleshooting

| Result | Fix |
| --- | --- |
| `Webhook not configured` | Set the URL and token, or point `CLAUDE_INBOX_ENV_FILE` at a file holding both |
| `CLAUDE_INBOX_ENV_FILE could not be read` | Check the path and file permissions |
| `"status": 401` or `403` | The token is wrong or revoked |
| `"status": 404` | Check the webhook URL |
| `request failed (URLError)` | Check the host name, DNS and network |
| `GROK_BOTS_FILE is not set` or `could not be read as JSON` | Set the path and check the JSON |
| Tools do not appear | Run `pip install -r requirements.txt` with the same Python, then `claude mcp list` |

## Tests

```
python -m unittest discover -s tests
```

HTTP is mocked; nothing is sent.

## License

MIT
