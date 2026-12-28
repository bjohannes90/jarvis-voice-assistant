# Troubleshooting

## Backend does not start

- Use Python 3.11+ and install `jarvis-backend/requirements.txt`, or use Docker
  Compose.
- Check the backend logs for a missing/misconfigured environment variable.
- `/health` confirms only that the Flask process responds; it does not test AI,
  TTS, or Home Assistant connectivity.

## API returns 503

- Set a non-empty `API_KEY` in the private `.env`; every `/api/*` route fails
  closed without it.
- Home Assistant endpoints also require `HOME_ASSISTANT_TOKEN`.
- High-consequence scripts require `JARVIS_CONFIRMATION_KEY` and a trusted client
  that performs the separate user-confirmation step.

## API returns 401

Send the same configured value in the `X-API-Key` header. Do not put keys in URLs
or commit them to Git.

## A provider is unavailable or returns 502

Check all three provider settings for that provider:

- API key is configured in the private environment.
- Model ID is current for the provider account.
- The SDK dependency is installed.

`GET /api/ai-providers` reports configuration presence only; it does not contact
the provider. A `502` means all selected providers failed. The response includes
provider names and exception types, not raw external error messages.

## HA entity read is denied

Add the exact entity ID to `HA_READ_ENTITY_ALLOWLIST` only after reviewing its
privacy and Assist/MCP exposure. This backend intentionally does not retrieve all
HA states.

## HA script request is denied

- Confirm the script name is part of the fixed JARVIS guarded-script contract.
- Confirm the corresponding script slug is in `HA_ALLOWED_SCRIPTS`.
- Confirm the script exists in the live HA instance.
- Temperature scripts need valid min/max environment bounds and one numeric
  `temperature` input.

If HA accepts a script request, the response says `triggered`; verify the final
state in Home Assistant. The backend does not claim that a device changed state.

## High-consequence confirmation expires or fails

Confirmation IDs are one-time and expire after `CONFIRMATION_TTL_SECONDS`.
Request a new confirmation after expiry or after a failed HA call. The exact
confirmation phrase must match the returned prompt. The second confirmation
credential must be supplied by a trusted user-facing client, never by a model.

## TTS is not returned

Text queries default to `include_audio: false`. To request audio, configure a TTS
provider and send `"include_audio": true`. TTS connectivity is separate from AI
provider status.

## Unsupported deployment instructions

This repository does not contain the claimed custom HA component, Alexa skill,
Google Action, memory synchronization API, or live deployment. Do not follow
archived examples that claim those features are available. See
[`PROJECT_STATUS.md`](../PROJECT_STATUS.md) and
[`CONFIGURATION.md`](../CONFIGURATION.md).
