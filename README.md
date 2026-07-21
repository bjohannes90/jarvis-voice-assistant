# Jarvis Voice Assistant

A unified AI voice assistant for Home Assistant that integrates ChatGPT, Claude, and Grok with a Jarvis-style voice. Works seamlessly across Nest Hub Max, Echo Show, and Home Assistant Companion App.

## Features

- 🎤 **Multi-Platform Support**: Nest Hub Max, Echo Show, Home Assistant app
- 🤖 **Multi-AI Backend**: ChatGPT, Claude, Grok unified into one response
- 🎵 **Jarvis Voice**: High-quality TTS with British accent (ElevenLabs)
- 🏠 **Home Assistant Native**: Custom integration with full HA integration
- 🔒 **Privacy First**: Optional local-only processing
- 📱 **Phone Support**: Works via Home Assistant Companion app

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    JARVIS Backend (Python/Node.js)          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │   ChatGPT    │  │    Claude    │  │     Grok     │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│         │                 │                 │               │
│         └─────────────────┴─────────────────┘               │
│                      │                                       │
│              ┌───────▼────────┐                             │
│              │  LLM Router    │                             │
│              │  (Pick best)   │                             │
│              └───────┬────────┘                             │
│                      │                                       │
│         ┌────────────┼────────────┐                         │
│         ▼            ▼            ▼                         │
│  ┌────────────┐ ┌──────────┐ ┌──────────┐                  │
│  │ElevenLabs  │ │ Azure TTS│ │Google TTS│                  │
│  │ (Jarvis)   │ │ (Jarvis) │ │ (Jarvis) │                  │
│  └────────────┘ └──────────┘ └──────────┘                  │
│         │            │            │                         │
└─────────┼────────────┼────────────┼───────────────────────┘
          │            │            │
          ▼            ▼            ▼
   ┌─────────────┬──────────────┬──────────────┐
   │  Nest Hub   │  Echo Show   │  Phone App   │
   │   Max       │              │ (HA Companion)
   └─────────────┴──────────────┴──────────────┘
```

## Quick Start

### Prerequisites

- Home Assistant 2024.1+
- Python 3.10+
- API Keys:
  - OpenAI (ChatGPT)
  - Anthropic (Claude)
  - xAI (Grok)
  - ElevenLabs (for Jarvis voice)
  - Google Cloud (for Nest Hub Max)
  - Amazon (for Echo Show Alexa Skill)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/bjohannes90/jarvis-voice-assistant.git
   cd jarvis-voice-assistant
   ```

2. **Set up Home Assistant integration**
   ```bash
   # Copy custom integration to Home Assistant
   cp -r homeassistant/custom_components/jarvis_assistant ~/.homeassistant/custom_components/
   ```

3. **Deploy backend service**
   ```bash
   cd jarvis-backend
   pip install -r requirements.txt
   cp .env.example .env
   # Edit .env with your API keys
   python app.py
   ```

4. **Configure Home Assistant**
   - Add to `configuration.yaml`:
   ```yaml
   jarvis_assistant:
     backend_url: "http://localhost:5000"
     tts_provider: "elevenlabs"  # or azure, google
     language: "en-US"
   ```

5. **Deploy Alexa Skill** (for Echo Show)
   ```bash
   cd alexa-jarvis-skill
   npm install
   # Follow AWS Lambda deployment guide
   ```

6. **Deploy Google Action** (for Nest Hub Max)
   - Use `google-action-config/`
   - Deploy to Google Actions Console

## Configuration

See [CONFIGURATION.md](./CONFIGURATION.md) for detailed setup instructions.

## Directory Structure

```
jarvis-voice-assistant/
├── README.md
├── CONFIGURATION.md
├── docker-compose.yml
├── .env.example
│
├── homeassistant/
│   └── custom_components/jarvis_assistant/
│       ├── __init__.py
│       ├── manifest.json
│       ├── services.yaml
│       ├── services/
│       │   ├── multi_ai_router.py
│       │   ├── jarvis_voice.py
│       │   └── webhook_handler.py
│       └── strings.json
│
├── jarvis-backend/
│   ├── app.py
│   ├── requirements.txt
│   ├── .env.example
│   ├── ai_routers/
│   │   ├── __init__.py
│   │   ├── chatgpt_router.py
│   │   ├── claude_router.py
│   │   └── grok_router.py
│   ├── tts/
│   │   ├── __init__.py
│   │   ├── elevenlabs_tts.py
│   │   ├── azure_tts.py
│   │   └── google_tts.py
│   ├── models/
│   │   └── request.py
│   └── utils/
│       └── logger.py
│
├── alexa-jarvis-skill/
│   ├── lambda/
│   │   ├── index.js
│   │   └── package.json
│   ├── skill.json
│   └── README.md
│
├── google-action-config/
│   ├── settings.yaml
│   ├── webhook_config.json
│   └── README.md
│
└── docs/
    ├── SETUP_GUIDE.md
    ├── API_REFERENCE.md
    └── TROUBLESHOOTING.md
```

## API Reference

### Backend Endpoint

**POST** `/api/query`

Request:
```json
{
  "text": "What's the weather like?",
  "user_id": "user_123",
  "device": "nest_hub_max",
  "ai_providers": ["chatgpt", "claude", "grok"]
}
```

Response:
```json
{
  "response": "The weather is partly cloudy with a high of 72 degrees.",
  "provider": "claude",
  "confidence": 0.95,
  "audio_url": "https://..../audio.mp3"
}
```

## Home Assistant Integration

Once installed, use the `call_service` action:

```yaml
service: jarvis_assistant.query
data:
  text: "Set the living room lights to 50 percent"
  device: "nest_hub_max"
```

## Troubleshooting

See [TROUBLESHOOTING.md](./docs/TROUBLESHOOTING.md) for common issues.

## Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Submit a pull request

## License

MIT License - See LICENSE file for details

## Support

For issues and questions:
- GitHub Issues: https://github.com/bjohannes90/jarvis-voice-assistant/issues
- Home Assistant Community: https://community.home-assistant.io/

## Credits

- Built on [Home Assistant](https://www.home-assistant.io/)
- Integrations: [hass-nabucasa](https://github.com/NabuCasa/hass-nabucasa), [Google Local SDK](https://github.com/NabuCasa/home-assistant-google-assistant-local-sdk)
- Voice: [ElevenLabs](https://elevenlabs.io/), [Azure Speech Services](https://azure.microsoft.com/en-us/products/ai-services/text-to-speech/)
