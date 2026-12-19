# Project status — 2026-12-19

## Status

This repository is a **legacy backend prototype**, not a complete or verified
Home Assistant deployment. JARVIS Core is the canonical project and live Home
Assistant remains authoritative for installed integrations, entity exposure,
scripts, device state, and runtime behavior.

This status describes repository contents only. It does not claim that any
external API key, provider account, Home Assistant connection, or physical action
has been tested.

## Present in this repository

- Flask backend endpoints in `jarvis-backend/app.py`.
- OpenAI, Anthropic, and xAI provider adapters in `jarvis-backend/ai_routers/`.
- Provider selection and concurrent multi-provider response collection.
- TTS adapter code for ElevenLabs, Azure, and Google Cloud.
- Experimental plugins, storage connectors, and memory modules.
- Docker Compose files for the backend and supporting services.
- A guarded Home Assistant connector that:
  - reads only entity IDs in `HA_READ_ENTITY_ALLOWLIST`;
  - invokes only fixed `script.jarvis_*` scripts also listed in
    `HA_ALLOWED_SCRIPTS`;
  - uses a short-lived, one-time confirmation flow plus a separate credential
    for unlock, vehicle, and siren scripts;
  - requires configured lower/upper bounds for temperature scripts.

The normal provider API does not execute Home Assistant actions. The optional
orchestrated API rejects the old raw multi-action endpoint. A `triggered` script
response is not independent verification of resulting device state.

## Not present or not verified

- No `homeassistant/custom_components/jarvis_assistant/` integration.
- No Alexa skill source or deployment.
- No Google Action source or deployment.
- No verified Node-RED flow, Assist/MCP setup, guarded-script YAML, or live HA
  exposure list.
- No runtime test against OpenAI, Anthropic, xAI, TTS, or Home Assistant.
- No confirmation that memory/storage modules match current JARVIS source-of-truth
  policy; do not enable automatic multi-backend synchronization.

## Provider configuration

Provider credentials and model IDs are supplied by the operator in a private
`.env` or secret manager. Model IDs are not hard-coded because supported IDs vary
by account and change over time. Missing keys/models/SDKs mark a provider
unavailable; requests to unavailable providers fail explicitly. The default
provider is ChatGPT only; select multiple providers explicitly when desired.

## Home Assistant boundary

Reads require an explicit entity allowlist. Writes require an explicit script
allowlist and use fixed guarded script names; arbitrary service calls, direct
state writes, and AI-generated action execution are disabled. High-consequence
operations are gated by a separate confirmation credential. The repository does
not deploy or enable any of these settings by default.

## Next verification gates

1. Configure current provider model IDs and local credentials, then test each
   provider using authenticated `/api/query` calls without storing keys in Git.
2. Verify the live Home Assistant entity exposure and reviewed guarded scripts.
   Configure only the required entity/script IDs and temperature bounds.
3. Test low-risk script execution in a reversible HA test surface, then verify the
   resulting state in Home Assistant.
4. Keep high-consequence actions unavailable until an independent confirmation
   client is available and the confirmation flow is tested.
5. Reconcile TTS, plugins, and memory modules individually before production use.
