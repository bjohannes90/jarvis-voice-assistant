# Safe backend checks

These examples call the local provider API only. They do not prove external
provider connectivity until configured credentials/model IDs are supplied, and
they do not control Home Assistant.

## Health

```bash
curl http://localhost:5000/health
```

## Query one provider

```bash
curl -X POST http://localhost:5000/api/query \
  -H "X-API-Key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Give me a concise summary of the weather.",
    "ai_providers": ["chatgpt"],
    "include_audio": false
  }'
```

## Compare selected providers

Set `AI_SELECTION_STRATEGY=all` in the private `.env`, restart the backend, then
send:

```json
{
  "text": "Explain the trade-offs of a heat pump.",
  "ai_providers": ["chatgpt", "claude", "grok"],
  "include_audio": false
}
```

The response contains the individual answers. It is not a consensus score.

## Check allowlisted HA reads

Configure `HOME_ASSISTANT_URL`, `HOME_ASSISTANT_TOKEN`, and a reviewed
`HA_READ_ENTITY_ALLOWLIST` first:

```bash
curl http://localhost:5000/api/ha-entities \
  -H "X-API-Key: $API_KEY"
```

## High-consequence confirmation

Do not use a model or model-controlled tool to confirm its own action. A
high-consequence script request returns a prompt and one-time ID but performs no
action. A trusted client must show the exact physical consequence and wait for
the user's approval before calling the confirmation endpoint. See
[`docs/API_REFERENCE.md`](docs/API_REFERENCE.md).

No sample in this file assumes a live Home Assistant connection, provider
availability, or successful device action.
