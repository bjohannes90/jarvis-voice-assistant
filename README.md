# Jarvis Voice Assistant

**Status: legacy integration prototype; not a deployed or production JARVIS
runtime.** JARVIS Core and its Home Assistant engineering layer are canonical.
This repository is being selectively reconciled; do not assume files here are
installed in Home Assistant.

## What is actually in this repository

- A Flask backend with configurable OpenAI, Anthropic, and xAI provider clients.
- Optional text-to-speech adapters and experimental plugins/storage modules.
- A Home Assistant REST connector restricted to an explicit entity read allowlist
  and fixed `script.jarvis_*` guarded-script allowlist.
- Docker Compose configuration for the backend and optional supporting services.

This checkout does **not** contain the advertised Home Assistant custom component,
Alexa skill, or Google Action. No provider credentials, Home Assistant connection,
device state, or deployment is included or verified here.

## Provider routing

The backend calls only the providers explicitly selected in `ai_providers`.
`AI_DEFAULT_PROVIDERS` defaults to one provider. `AI_SELECTION_STRATEGY` supports:

- `best` (compatibility name): query all selected providers concurrently, then
  choose the first successful provider in the requested order; it does not score
  model quality.
- `first`: try providers in order until one succeeds.
- `all`: query selected providers concurrently and return each response.
- `consensus` remains a compatibility alias for `all`; it does not mean the
  models agreed.

Set current model IDs supported by your provider accounts in `.env`; model names
are intentionally not guessed or hard-coded. Provider API keys belong only in
your local `.env` or a secret manager.

## Home Assistant access boundary

Home Assistant reads are limited to entity IDs in `HA_READ_ENTITY_ALLOWLIST`.
Writes are limited to the fixed guarded script names in
[`orchestration/systems/home-assistant/contracts/guarded-scripts.md`](https://github.com/bjohannes90/Jarvis-HA-AI-Integration/blob/main/orchestration/systems/home-assistant/contracts/guarded-scripts.md).
The backend does not accept arbitrary entity IDs, service names, or model-generated
actions. Scripts must also be listed in `HA_ALLOWED_SCRIPTS`; high-consequence
scripts first return a one-time, short-lived confirmation request, then require
the exact user-visible phrase and a separate `JARVIS_CONFIRMATION_KEY`.
Temperature scripts require explicit lower and upper bounds. An API response
reports that a script was **triggered**, not that its physical effect was
independently verified.

The script definitions and Assist/MCP exposure policy must be reviewed and
configured in Home Assistant separately. This repository does not include a
voice/UI confirmation client; do not make high-consequence confirmation
credentials available to AI models or their tools. It does not deploy HA scripts.
Keep Home Assistant tokens and confirmation credentials out of Git.

## Local setup

1. Copy `.env.example` to `.env`.
2. Set `API_KEY` to a long random value, set the provider API keys and current
   model IDs, then keep `.env` private.
3. If connecting to Home Assistant, set its URL/token and populate the read and
   script allowlists only after reviewing the corresponding live HA exposure and
   guarded scripts. Leave the allowlists empty to disable HA access.
4. Start the backend:

   ```bash
   docker compose up --build -d
   ```

5. Check health and submit an authenticated text query:

   ```bash
   curl http://localhost:5000/health
   curl -X POST http://localhost:5000/api/query \
     -H "X-API-Key: $API_KEY" \
     -H "Content-Type: application/json" \
     -d '{"text":"Hello Jarvis","ai_providers":["chatgpt"],"include_audio":false}'
   ```

`/health` is intentionally unauthenticated; all `/api/*` routes require
`X-API-Key`. Bind or firewall the service to a trusted local network. Do not
publish it directly to the internet.

## API

See [`docs/API_REFERENCE.md`](docs/API_REFERENCE.md) for request and response
formats. The normal entry point is `/api/query`; `app_orchestrated.py` provides
an optional query route, but raw `/api/multi-action` execution is disabled.

## Project status and setup details

- [`PROJECT_STATUS.md`](PROJECT_STATUS.md) — verified implementation and gaps.
- [`CONFIGURATION.md`](CONFIGURATION.md) — environment and guarded HA setup.
- [`SETUP_GUIDE.md`](SETUP_GUIDE.md) — local backend setup only.
- [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md) — supported checks.
