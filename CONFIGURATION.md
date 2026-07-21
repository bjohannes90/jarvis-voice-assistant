# Configuration Guide

## Prerequisites

### API Keys Required

1. **OpenAI (ChatGPT)**
   - Get key: https://platform.openai.com/api-keys
   - Keep secure in `.env`

2. **Anthropic (Claude)**
   - Get key: https://console.anthropic.com/
   - Keep secure in `.env`

3. **xAI (Grok)**
   - Get key: https://console.grok.com/ (or via xAI)
   - Keep secure in `.env`

4. **ElevenLabs (Jarvis Voice)**
   - Sign up: https://elevenlabs.io/
   - Create voice clone or use existing voice
   - Get API key and Voice ID

5. **Google Cloud (Nest Hub Max)**
   - Create project: https://console.cloud.google.com/
   - Enable Google Assistant API
   - Create OAuth 2.0 credentials

6. **Amazon Web Services (Echo Show)**
   - Create Alexa Skill in Developer Console
   - Set up Lambda function
   - Get skill ID

## Environment Setup

### 1. Backend Service (.env)

```bash
cp jarvis-backend/.env.example jarvis-backend/.env
```

Edit `jarvis-backend/.env`:

```env
# API Keys
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
GROK_API_KEY=grok_...

# ElevenLabs
ELEVENLABS_API_KEY=sk_...
ELEVENLABS_VOICE_ID=JZ1eUVCV5j7hNrk26TSt  # Jarvis-like voice

# Google Cloud
GOOGLE_APPLICATION_CREDENTIALS=/path/to/credentials.json
GOOGLE_PROJECT_ID=your-project-id

# Alexa
ALEXA_SKILL_ID=amzn1.ask.skill...
ALEXA_CLIENT_ID=your-client-id
ALEXA_CLIENT_SECRET=your-client-secret

# Backend
BACKEND_URL=http://localhost:5000
BACKEND_PORT=5000
BACKEND_HOST=0.0.0.0
DEBUG=false

# Logging
LOG_LEVEL=INFO
```

### 2. Home Assistant Configuration

Add to `configuration.yaml`:

```yaml
jarvis_assistant:
  backend_url: "http://localhost:5000"
  tts_provider: "elevenlabs"  # Options: elevenlabs, azure, google
  language: "en-US"
  voice_id: "JZ1eUVCV5j7hNrk26TSt"
  ai_providers:
    - "chatgpt"
    - "claude"
    - "grok"
  selection_strategy: "best"  # Options: best, first, consensus
```

### 3. Google Cloud Setup (Nest Hub Max)

#### Create OAuth Credentials

1. Go to https://console.cloud.google.com/
2. Create new project: "Jarvis Assistant"
3. Enable APIs:
   - Google Assistant API
   - Dialogflow API
   - Cloud Speech-to-Text API
4. Create OAuth 2.0 credentials:
   - Type: Web Application
   - Authorized redirect URIs: `http://localhost:5000/auth/google/callback`
5. Download JSON credentials → save as `google-credentials.json`
6. Add to `.env`:
   ```env
   GOOGLE_APPLICATION_CREDENTIALS=/path/to/google-credentials.json
   ```

#### Deploy Google Action

1. Go to https://console.actions.google.com/
2. Create new action: "Jarvis Voice Assistant"
3. Choose "Custom experience"
4. Configure fulfillment webhook:
   ```
   https://your-domain.com/api/google/fulfillment
   ```
5. Add custom intents in `google-action-config/settings.yaml`

### 4. Alexa Skill Setup (Echo Show)

#### Create Alexa Skill

1. Go to https://developer.amazon.com/alexa/console/ask
2. Create new skill:
   - Name: "Jarvis Assistant"
   - Model: "Custom"
   - Hosting: "Alexa-Hosted (Node.js)"
3. Add custom intents in `alexa-jarvis-skill/skill.json`
4. Deploy Lambda function (code in `alexa-jarvis-skill/lambda/`)
5. Configure endpoint:
   ```
   https://your-domain.com/api/alexa/fulfillment
   ```
6. Add skill ID to `.env`

### 5. ElevenLabs Voice Configuration

#### Option A: Use Existing Voice (Recommended)

Pre-configured Jarvis-like voices:

```env
# British accent, sophisticated tone
ELEVENLABS_VOICE_ID=JZ1eUVCV5j7hNrk26TSt  # Default Jarvis-like
```

Other British voices:
- `pNInz6obpgDQGcFmaJgB` - American (use for alternative)
- `EXAVITQu4vr4xnSDxMaL` - British (Serena)
- `g5CIjZEefAQLP7XZqAje` - British male

#### Option B: Clone Your Own Voice

1. Record 1-2 minutes of clear audio
2. Upload to ElevenLabs Voice Lab
3. Clone voice → get Voice ID
4. Add to `.env`: `ELEVENLABS_VOICE_ID=your-cloned-voice-id`

### 6. Home Assistant Integration Installation

```bash
# Copy integration
mkdir -p ~/.homeassistant/custom_components/jarvis_assistant
cp -r homeassistant/custom_components/jarvis_assistant/* ~/.homeassistant/custom_components/jarvis_assistant/

# Restart Home Assistant
ha core restart
```

Or use HACS:
1. HACS → Integrations → Create integration
2. Add custom repository: `https://github.com/bjohannes90/jarvis-voice-assistant`
3. Install "Jarvis Assistant"

## Docker Deployment

### Using Docker Compose

```bash
cp .env.example .env
# Edit .env with your API keys

docker-compose up -d
```

This starts:
- Jarvis Backend (port 5000)
- Redis cache (port 6379)
- Optional: PostgreSQL for logging

### Using Docker Only

```bash
docker build -t jarvis-assistant:latest .
docker run -d \
  --name jarvis \
  -p 5000:5000 \
  --env-file .env \
  jarvis-assistant:latest
```

## Home Assistant Device Setup

### Nest Hub Max

1. Ensure Google Home app is linked to Home Assistant
2. In Home Assistant: Settings → Devices & Services → Google Assistant
3. Sync devices
4. Configure in Nest Hub Max settings

### Echo Show

1. Enable Alexa Skill in Alexa app
2. Link Home Assistant account
3. Authorize skill access to Jarvis backend
4. Test with: "Alexa, ask Jarvis what's the weather"

### Phone (Home Assistant Companion App)

1. Install Home Assistant Companion app
2. Settings → Voice Assistant
3. Select "Jarvis Assistant" from list
4. Test voice commands

## Testing

### Test Backend Service

```bash
curl -X POST http://localhost:5000/api/query \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Hello Jarvis",
    "user_id": "test_user",
    "device": "phone",
    "ai_providers": ["chatgpt", "claude"]
  }'
```

### Test Home Assistant Integration

In Home Assistant Developer Tools → Services:

```yaml
service: jarvis_assistant.query
data:
  text: "Set the temperature to 72 degrees"
  device: "nest_hub_max"
```

### Test Alexa Skill

```
"Alexa, ask Jarvis what time is it"
```

### Test Google Action

Via Google Home app or Nest Hub Max:

```
"Hey Google, talk to Jarvis"
```

## Security Best Practices

1. **Never commit API keys** to Git
2. **Use `.env` files** with `.env` in `.gitignore`
3. **Enable HTTPS** for production (use reverse proxy like Nginx)
4. **Restrict webhook URLs** to known IPs if possible
5. **Use environment variables** for all secrets
6. **Enable rate limiting** on backend endpoints
7. **Log API usage** for audit trails

## Performance Tuning

### Caching

```env
REDIS_URL=redis://localhost:6379
CACHE_TTL=3600  # Cache responses for 1 hour
```

### Timeouts

```env
API_TIMEOUT=30  # Seconds
TTS_TIMEOUT=15  # Seconds
```

### Concurrency

```env
MAX_CONCURRENT_REQUESTS=10
WORKER_COUNT=4  # Gunicorn workers
```

## Troubleshooting

See [docs/TROUBLESHOOTING.md](./docs/TROUBLESHOOTING.md) for common issues and solutions.
