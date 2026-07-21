# Jarvis Voice Assistant - Complete Installation Guide

## 🎯 Full System Setup

This guide covers the complete installation of Jarvis Voice Assistant across all platforms.

## 📋 Prerequisites

### API Keys Required
- OpenAI (ChatGPT): https://platform.openai.com/api-keys
- Anthropic (Claude): https://console.anthropic.com/
- xAI (Grok): https://console.grok.com/
- ElevenLabs (Voice): https://elevenlabs.io/
- Google Cloud: https://console.cloud.google.com/
- AWS/Amazon: https://aws.amazon.com/ & https://developer.amazon.com/
- Google Drive: Service account credentials

### Hardware/Software
- Home Assistant 2024.1+
- Python 3.11+
- Docker & Docker Compose (recommended)
- Nest Hub Max (for Google)
- Echo Show (for Alexa)
- Home Assistant Companion App (phone)

## 🚀 Installation Steps

### 1. Backend Service Setup

```bash
# Clone repository
git clone https://github.com/bjohannes90/jarvis-voice-assistant.git
cd jarvis-voice-assistant

# Setup environment
cp .env.example .env
# Edit .env with your API keys

# Option A: Docker (Recommended)
docker-compose up -d

# Option B: Manual
cd jarvis-backend
pip install -r requirements.txt
python app_orchestrated.py
```

### 2. Home Assistant Integration

```bash
# Copy custom integration
mkdir -p ~/.homeassistant/custom_components/
cp -r homeassistant/custom_components/jarvis_assistant ~/.homeassistant/custom_components/

# Restart Home Assistant
ha core restart
```

**Add to configuration.yaml:**
```yaml
jarvis_assistant:
  backend_url: "http://localhost:5000"
  tts_provider: "elevenlabs"
  language: "en-US"
```

### 3. Alexa Skill Setup (Echo Show)

```bash
# Create Alexa Skill
# 1. Go to https://developer.amazon.com/alexa/console/ask
# 2. Create skill: "Jarvis Assistant"
# 3. Copy lambda/index.py to Alexa-hosted Lambda
# 4. Set environment variable: BACKEND_URL=https://your-domain.com
# 5. Configure intents from alexa-jarvis-skill/skill.json
# 6. Build and deploy
```

**Test:**
```
"Alexa, ask Jarvis what's the weather"
"Alexa, ask Jarvis to turn on the living room lights"
```

### 4. Google Actions Setup (Nest Hub Max)

```bash
# Deploy webhook handler
python google-action-config/webhook_handler.py

# Or use Cloud Functions:
gcloud functions deploy jarvis_google_actions \
  --runtime python311 \
  --trigger-http \
  --allow-unauthenticated
```

**Configure Google Actions:**
1. Go to https://console.actions.google.com/
2. Create new action
3. Upload settings from google-action-config/settings.yaml
4. Set webhook URL in fulfillment settings
5. Deploy to Nest Hub Max

**Test:**
```
"Hey Google, talk to Jarvis"
"Hey Google, ask Jarvis to control the lights"
```

### 5. Phone (Home Assistant Companion App)

```bash
# Install app
- iOS: App Store
- Android: Google Play

# Configure
1. Open app
2. Settings > Voice Assistant
3. Select "Jarvis Voice Assistant"
4. Test voice commands
```

## 🧠 Memory & Storage Configuration

### Google Drive Setup

```bash
# Create service account
1. Go to https://console.cloud.google.com/
2. Create service account
3. Generate JSON key
4. Share Google Drive folder with service account email
5. Set .env variables:
   GOOGLE_DRIVE_CREDENTIALS=/path/to/credentials.json
   GOOGLE_DRIVE_FOLDER_ID=your-folder-id
```

### Cloud Storage Setup

**AWS S3:**
```bash
CLOUD_STORAGE_PROVIDER=aws
CLOUD_STORAGE_BUCKET=jarvis-memory
AWS_ACCESS_KEY_ID=your-key
AWS_SECRET_ACCESS_KEY=your-secret
```

**Azure Blob:**
```bash
CLOUD_STORAGE_PROVIDER=azure
CLOUD_STORAGE_BUCKET=jarvis-memory
AZURE_STORAGE_CONNECTION_STRING=your-connection-string
```

**Google Cloud Storage:**
```bash
CLOUD_STORAGE_PROVIDER=gcs
CLOUD_STORAGE_BUCKET=jarvis-memory
GOOGLE_APPLICATION_CREDENTIALS=/path/to/credentials.json
```

## 📱 Using Jarvis

### Voice Commands Examples

**Information Queries:**
- "Jarvis, what's the weather?"
- "Jarvis, tell me the news"
- "Jarvis, what time is it?"
- "Jarvis, what's my calendar?"

**Home Control:**
- "Jarvis, turn on the living room lights"
- "Jarvis, set the temperature to 72 degrees"
- "Jarvis, lock the front door"
- "Jarvis, activate movie scene"

**Multi-tasking (Simultaneous):**
- "Jarvis, turn on the lights, play music, and tell me the weather"
- "Jarvis, set the temperature, close the blinds, and set a reminder"
- All actions execute in parallel, single Jarvis response

### Services in Home Assistant

```yaml
# Simple query
service: jarvis_assistant.query
data:
  text: "What's the weather?"
  device: "nest_hub_max"

# Set context (for memory)
service: jarvis_assistant.set_context
data:
  context_type: "user_preference"
  context_data: '{"favorite_temperature": 72}'
```

## 🔐 Security

### Best Practices

1. **API Keys**: Store in `.env`, never commit to git
2. **HTTPS**: Always use HTTPS for remote access
3. **Authentication**: Enable API key auth on webhook endpoints
4. **Firewall**: Restrict backend access to known IPs
5. **Audit Logs**: Enable logging for all API calls
6. **Backups**: Regular backups to all storage backends

### Firewall Rules

```bash
# Only allow Google Actions IP
GOOGLE_ACTIONS_IP=142.250.0.0/15

# Only allow Alexa IP
ALEXA_IP=205.231.0.0/16

# Home Assistant only
HA_IP=192.168.1.0/24
```

## 🔧 Troubleshooting

### Backend not responding
```bash
# Check service
curl http://localhost:5000/health

# View logs
docker logs jarvis-backend

# Restart
docker-compose restart jarvis-backend
```

### Memory sync issues
```bash
# Force sync
curl -X POST http://localhost:5000/api/memory/sync

# Check backend status
curl http://localhost:5000/api/ha-entities
```

### Voice not working
- Check ElevenLabs credentials
- Verify audio device permissions
- Check TTS provider configuration

## 📚 API Documentation

See `docs/API_REFERENCE.md` for complete API documentation.

## 🤝 Contributing

Contributions welcome! Please see CONTRIBUTING.md

## 📄 License

MIT License - See LICENSE file
