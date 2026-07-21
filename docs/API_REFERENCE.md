# API Reference - Jarvis Voice Assistant

## Base URL

```
http://localhost:5000 (local)
https://jarvis.yourdomain.com (production)
```

## Authentication

All endpoints support optional API key authentication:

```bash
X-API-Key: your-api-key
```

## Orchestrated Query Endpoint

### POST `/api/query-orchestrated`

Executes a query using conglomerated AI with full multitasking support.

**Request:**
```json
{
  "text": "Set the living room lights to 50% brightness and tell me the weather",
  "user_id": "user_123",
  "device": "nest_hub_max",
  "ai_providers": ["chatgpt", "claude", "grok"]
}
```

**Response:**
```json
{
  "task_id": "task_a1b2c3d4",
  "query": "Set the living room lights to 50% brightness and tell me the weather",
  "response": "I've set the living room lights to 50% brightness. The weather is partly cloudy with a high of 72 degrees.",
  "voice_output": "I've set the living room lights to 50% brightness. The weather is partly cloudy with a high of 72 degrees.",
  "execution_time": 2.34,
  "actions_executed": [
    {
      "service": "light.turn_on",
      "target": {"entity_id": "light.living_room"},
      "data": {"brightness": 128},
      "status": "success"
    }
  ],
  "ai_contributors": [
    {"provider": "chatgpt", "confidence": 0.95, "contribution": "primary_response"},
    {"provider": "claude", "confidence": 0.92, "contribution": "consensus"},
    {"provider": "grok", "confidence": 0.88, "contribution": "consensus"}
  ],
  "plugins_used": ["weather"],
  "timestamp": "2026-07-21T17:55:00Z"
}
```

## Multi-Action Endpoint

### POST `/api/multi-action`

Execute multiple actions simultaneously.

**Request:**
```json
{
  "actions": [
    {"action": "light.turn_on", "entity": "light.living_room", "brightness": 255},
    {"action": "climate.set_temperature", "entity": "climate.home", "temperature": 72},
    {"action": "media_player.play", "entity": "media_player.speaker"}
  ]
}
```

**Response:**
```json
{
  "task_id": "task_x1y2z3w4",
  "actions_executed": [
    {"service": "light.turn_on", "status": "success"},
    {"service": "climate.set_temperature", "status": "success"},
    {"service": "media_player.play", "status": "success"}
  ],
  "execution_time": 1.15
}
```

## Home Assistant Entities Endpoint

### GET `/api/ha-entities`

Get all Home Assistant entities.

**Response:**
```json
{
  "entities": {
    "light": [
      {"entity_id": "light.living_room", "state": "on", "brightness": 255},
      {"entity_id": "light.bedroom", "state": "off"}
    ],
    "climate": [
      {"entity_id": "climate.home", "state": "heat", "current_temperature": 70}
    ],
    "lock": [
      {"entity_id": "lock.front_door", "state": "locked"}
    ]
  },
  "total": 5
}
```

## Home Assistant Automations Endpoint

### GET `/api/ha-automations`

Get all Home Assistant automations.

**Response:**
```json
{
  "automations": [
    {
      "entity_id": "automation.morning_routine",
      "state": "on",
      "description": "Morning routine at 7 AM"
    }
  ],
  "count": 1
}
```

## Task Status Endpoint

### GET `/api/task-status/{task_id}`

Get status of a specific task.

**Response:**
```json
{
  "task_id": "task_a1b2c3d4",
  "query": "Turn on the lights",
  "response": "I've turned on the lights",
  "status": "completed",
  "execution_time": 0.85,
  "timestamp": "2026-07-21T17:55:00Z"
}
```

## Task History Endpoint

### GET `/api/task-history?limit=10`

Get recent task history.

**Response:**
```json
{
  "tasks": [
    {"task_id": "task_a1b2c3d4", "query": "Turn on the lights", "response": "..."},
    {"task_id": "task_b2c3d4e5", "query": "What's the weather?", "response": "..."}
  ],
  "count": 2
}
```

## Available Plugins Endpoint

### GET `/api/available-plugins`

Get list of available plugins.

**Response:**
```json
{
  "plugins": ["weather", "calendar", "news", "spotify", "traffic"],
  "count": 5
}
```

## AI Status Endpoint

### GET `/api/ai-status`

Get status of all AI providers.

**Response:**
```json
{
  "providers": [
    {"name": "ChatGPT", "status": "active"},
    {"name": "Claude", "status": "active"},
    {"name": "Grok", "status": "active"}
  ],
  "mode": "conglomeration-enabled"
}
```

## Health Check Endpoint

### GET `/health`

Basic health check.

**Response:**
```json
{
  "status": "healthy",
  "service": "Jarvis Voice Assistant Backend",
  "version": "2.0",
  "mode": "orchestrated-conglomeration",
  "timestamp": "2026-07-21T17:55:00Z"
}
```

## Error Responses

### 400 Bad Request
```json
{"error": "Missing required field: text"}
```

### 404 Not Found
```json
{"error": "Endpoint not found"}
```

### 500 Internal Server Error
```json
{"error": "Internal server error"}
```

## Rate Limiting

Default: 100 requests per minute per IP address.

Headers:
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 99
X-RateLimit-Reset: 1626900000
```

## Webhook Integration

### Home Assistant Service Call

```yaml
service: jarvis_assistant.query
data:
  text: "Tell me the weather"
  device: "home_assistant"
```

### Alexa Intent Request

```json
{
  "request": {
    "type": "IntentRequest",
    "intent": {
      "name": "QueryIntent",
      "slots": {
        "query": {"value": "what is the weather"}
      }
    }
  }
}
```

### Google Actions Fulfillment

```json
{
  "queryInput": {
    "text": "turn on the lights"
  },
  "session": "projects/my-project/agent/sessions/session-id"
}
```

## Code Examples

### Python

```python
import requests
import json

url = "http://localhost:5000/api/query-orchestrated"
payload = {
    "text": "Turn on the lights",
    "user_id": "user_123",
    "device": "nest_hub_max"
}

response = requests.post(url, json=payload)
result = response.json()
print(result['response'])
```

### JavaScript

```javascript
const query = "Turn on the lights";

fetch('http://localhost:5000/api/query-orchestrated', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({
    text: query,
    user_id: 'user_123',
    device: 'nest_hub_max'
  })
})
.then(res => res.json())
.then(data => console.log(data.response));
```

### cURL

```bash
curl -X POST http://localhost:5000/api/query-orchestrated \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Turn on the lights",
    "user_id": "user_123",
    "device": "nest_hub_max"
  }'
```

## Webhooks

Jarvis fires these events:

- `jarvis_query_complete` - Query completed
- `jarvis_action_executed` - Home Assistant action executed
- `jarvis_error` - Error occurred

## Limits

- Max query length: 1000 characters
- Max concurrent requests: 10
- Max response time: 30 seconds
- Max audio file size: 25MB

## Support

For API issues, see:
- GitHub Issues: https://github.com/bjohannes90/jarvis-voice-assistant/issues
- Documentation: https://github.com/bjohannes90/jarvis-voice-assistant/wiki
