# Local backend setup

This guide starts the backend prototype in this repository. It does not configure
or deploy Home Assistant, Assist/MCP, Node-RED, Alexa, Google Home, or mobile voice
clients.

## Requirements

- Python 3.11+ or Docker Compose.
- An API key and a current model ID for each AI provider you choose to use.
- For optional Home Assistant access: a local HA URL/token, reviewed entity IDs,
  and existing guarded `script.jarvis_*` scripts.

## Configure

```bash
git clone https://github.com/bjohannes90/jarvis-voice-assistant.git
cd jarvis-voice-assistant
cp .env.example .env
```

Edit `.env`. Set a long random `API_KEY`; set the provider credentials/model IDs;
and keep all secrets local. See [CONFIGURATION.md](CONFIGURATION.md) for the HA
read/write allowlists and confirmation flow. Empty allowlists leave HA access
disabled.

## Run with Docker Compose

```bash
docker compose up --build -d
docker compose logs -f jarvis-backend
```

The backend health check is unauthenticated. Every `/api/*` route needs
`X-API-Key`. Redis is only reachable on the Compose network. Do not expose the
backend publicly.

## Run without Docker

```bash
cd jarvis-backend
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python app.py
```

`app_orchestrated.py` is an optional WSGI entry point for query history:

```bash
gunicorn --bind 127.0.0.1:5000 app_orchestrated:app
```

It uses the same API authentication and guarded HA script routes. Its legacy
`/api/multi-action` route returns `410 Gone`; AI-generated raw service calls are
not executed.

## Verify provider routing

The following checks the HTTP interface without requesting speech or controlling
Home Assistant:

```bash
curl http://localhost:5000/health
curl -X POST http://localhost:5000/api/query \
  -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"text":"Hello Jarvis","ai_providers":["chatgpt"],"include_audio":false}'
```

For multi-provider comparison, request `["chatgpt","claude","grok"]` and set
`AI_SELECTION_STRATEGY=all`. This returns the individual provider responses; it
does not infer consensus.

## Verify Home Assistant access

Do not begin with live scripts. First configure only reviewed read entities and
confirm `/api/ha-entities` returns only that allowlist. Then test one low-risk
guarded script on an approved reversible test surface and independently verify
its final state in Home Assistant.

High-consequence scripts return a confirmation prompt and one-time ID. They run
only after a separate caller presents the exact prompt, the one-time ID, and the
confirmation credential. Never expose that credential to an AI model or its tool
context. This repository does not include a voice/UI confirmation client.

## Not included

There is no custom Home Assistant integration, Alexa skill, Google Action, or
live deployment in this repository. For the canonical JARVIS architecture and
safety contracts, see [Jarvis Core](https://github.com/bjohannes90/Jarvis-HA-AI-Integration).
