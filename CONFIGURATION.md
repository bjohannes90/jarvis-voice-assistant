# Configuration

This configures the repository's backend prototype. It does not install a Home
Assistant custom integration, Alexa skill, or Google Action; none of those sources
are present in this repository.

## Backend environment

Copy the example and keep the result out of Git:

```bash
cp .env.example .env
```

Set at least:

```dotenv
API_KEY=<long-random-value>
OPENAI_API_KEY=<provider-key>
OPENAI_MODEL=<current-model-id-for-your-account>
AI_DEFAULT_PROVIDERS=chatgpt
```

To enable other providers, set their API key and current model ID:

```dotenv
ANTHROPIC_API_KEY=<provider-key>
ANTHROPIC_MODEL=<current-model-id-for-your-account>
GROK_API_KEY=<provider-key>
GROK_MODEL=<current-model-id-for-your-account>
GROK_API_URL=https://api.x.ai/v1
```

Model IDs are deliberately supplied by the operator rather than guessed. The
backend marks a provider unavailable unless its SDK, key, and model ID are all
configured. `AI_DEFAULT_PROVIDERS` is a comma-separated default; individual
requests may select any subset of `chatgpt`, `claude`, and `grok`.

The API requires `X-API-Key` on every `/api/*` route. `/health` is public and does
not expose provider status. Set `CORS_ORIGINS` to exact trusted browser origins;
CORS is not a substitute for network restrictions. Do not publish this backend
directly to the internet.

## Home Assistant reads and writes

Home Assistant access is disabled until explicitly configured:

```dotenv
HOME_ASSISTANT_URL=http://homeassistant.local:8123
HOME_ASSISTANT_TOKEN=<local-long-lived-token>
HA_READ_ENTITY_ALLOWLIST=sensor.example_temperature
HA_ALLOWED_SCRIPTS=jarvis_living_room_lights,jarvis_set_house_temperature
```

Populate `HA_READ_ENTITY_ALLOWLIST` only with entities reviewed for the intended
AI context. The connector does not enumerate all Home Assistant states.
`HA_ALLOWED_SCRIPTS` accepts only fixed script slugs from the JARVIS guarded-script
contract; arbitrary entity IDs, service names, and script inputs are rejected.
The actual scripts must already exist and be reviewed in Home Assistant.

Temperature scripts require explicit bounds in Home Assistant's configured unit:

```dotenv
HA_HOME_TEMP_MIN=65
HA_HOME_TEMP_MAX=75
HA_GARAGE_TEMP_MIN=50
HA_GARAGE_TEMP_MAX=70
```

Choose ranges intentionally; do not copy these example values as a
recommendation. The connector fails closed when bounds are missing or invalid.

Unlock, Tesla start/access, Homelink, and siren scripts use a separate two-step
confirmation flow:

1. `POST /api/ha/scripts/<script>` creates a short-lived request and returns a
   human-readable confirmation phrase plus a one-time ID. It does not execute the
   script.
2. A trusted user interface must display the physical consequence and obtain the
   user's explicit approval. Only then may it call
   `POST /api/ha/confirmations/<id>` with the exact phrase and the
   `X-Jarvis-Confirmation` header.
3. The backend consumes the request before invoking the guarded script. Replays,
   expired IDs, missing credentials, and mismatched phrases fail closed.

Keep `JARVIS_CONFIRMATION_KEY` in a trusted confirmation client, never in model
prompts or tools available to an AI. This repository does not include that user
interface. Leave high-consequence script slugs out of `HA_ALLOWED_SCRIPTS` until
the independent confirmation client is implemented and tested. Pending requests
are stored in SQLite at `CONFIRMATION_DB_PATH` and expire after
`CONFIRMATION_TTL_SECONDS` (1–600 seconds).

## Optional speech output

Text queries work without TTS. To request audio, configure one supported TTS
provider in the local environment and pass `"include_audio": true`. TTS APIs are
not exercised by the provider-router tests.

## Docker

The Compose file starts the backend and local supporting services:

```bash
docker compose up --build -d
docker compose logs -f jarvis-backend
```

The backend listens on port 5000. Redis is internal to the Compose network and is
not published on the host. Use a private LAN/firewall policy; do not use
unauthenticated public ingress.

## Current Home Assistant architecture

JARVIS Core's Home Assistant authority, Assist/MCP exposure, and guarded-script
contracts are canonical. Live Home Assistant is authoritative for runtime state.
Repository configuration is not evidence that an integration or script is
installed. See [Project Status](PROJECT_STATUS.md) and the canonical
[AI bridge design](https://github.com/bjohannes90/Jarvis-HA-AI-Integration/blob/main/orchestration/systems/home-assistant/architecture/ai-bridge.md).
