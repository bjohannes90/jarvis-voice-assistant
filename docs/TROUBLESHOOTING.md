# Troubleshooting Guide

## Common Issues

### Backend Not Starting

**Symptom:** Backend service won't start

**Solutions:**
1. Check port 5000 is available
   ```bash
   lsof -i :5000
   # Kill if needed: kill -9 <PID>
   ```

2. Check Python version
   ```bash
   python --version  # Should be 3.11+
   ```

3. Install dependencies
   ```bash
   cd jarvis-backend
   pip install -r requirements.txt
   ```

4. Check .env file
   ```bash
   cat .env
   # Verify all required keys are present
   ```

### AI Providers Not Responding

**Symptom:** "All providers failed" error

**Solutions:**
1. Verify API keys in .env
   ```bash
   echo $OPENAI_API_KEY
   ```

2. Test each provider individually
   ```bash
   python -c "from ai_routers.chatgpt_router import ChatGPTRouter; ChatGPTRouter().query('test')"
   ```

3. Check API rate limits
   - OpenAI: https://platform.openai.com/account/rate-limits
   - Anthropic: https://console.anthropic.com/
   - xAI: Check Grok console

### Home Assistant Connection Failed

**Symptom:** Can't connect to Home Assistant

**Solutions:**
1. Verify HA is running
   ```bash
   curl http://homeassistant.local:8123
   ```

2. Generate long-lived token
   - Home Assistant > Profile > Long-lived access tokens
   - Add to .env: `HOME_ASSISTANT_TOKEN=your-token`

3. Check URL in .env
   ```bash
   HOME_ASSISTANT_URL=http://homeassistant.local:8123
   ```

### Google Drive Sync Not Working

**Symptom:** Memory not syncing to Google Drive

**Solutions:**
1. Verify credentials
   ```bash
   ls -la $GOOGLE_DRIVE_CREDENTIALS
   ```

2. Check folder permissions
   - Share folder with service account email
   - Email format: `name@project.iam.gserviceaccount.com`

3. Enable Google Drive API
   - Google Cloud Console > APIs > Google Drive API
   - Enable it

4. Test connection
   ```bash
   python -c "from connectors.storage.google_drive_connector import GoogleDriveConnector; gc = GoogleDriveConnector(); print(gc.list_keys())"
   ```

### Voice Output Not Working

**Symptom:** No audio or incorrect voice

**Solutions:**
1. Check TTS provider
   ```bash
   # Verify in .env
   TTS_PROVIDER=elevenlabs
   ELEVENLABS_API_KEY=sk_...
   ```

2. Test ElevenLabs
   ```bash
   python -c "from tts.elevenlabs_tts import ElevenLabsTTS; tts = ElevenLabsTTS(); print(tts.synthesize('Hello')[:50])"
   ```

3. Check voice ID
   ```bash
   # Default: JZ1eUVCV5j7hNrk26TSt (Jarvis-like voice)
   # Can be customized in .env
   ELEVENLABS_VOICE_ID=JZ1eUVCV5j7hNrk26TSt
   ```

### Alexa Skill Not Responding

**Symptom:** Alexa says "I don't know that one"

**Solutions:**
1. Check skill is deployed
   - https://developer.amazon.com/alexa/console/ask
   - Verify skill status is "Available"

2. Verify Lambda endpoint
   - Configuration > Endpoint
   - Should be HTTPS (not HTTP)
   - Test invocation

3. Check CloudWatch logs
   ```bash
   aws logs tail /aws/lambda/ask-jarvis-skill --follow
   ```

4. Verify backend URL in Lambda
   ```bash
   # Environment variable
   BACKEND_URL=https://your-domain.com
   ```

### Google Actions Not Working

**Symptom:** "Talk to Jarvis" not available

**Solutions:**
1. Verify action is published
   - https://console.actions.google.com/
   - Status should be "Active"

2. Check webhook URL
   - Setup > Fulfillment
   - URL must be HTTPS
   - Must be publicly accessible

3. Test webhook
   ```bash
   curl -X POST https://your-domain.com/api/google/fulfillment \
     -H "Content-Type: application/json" \
     -d '{"queryInput": {"text": "test"}}'
   ```

4. Check CloudLogs
   ```bash
   gcloud functions logs read jarvis-google-actions --limit 50
   ```

### High Latency/Slow Responses

**Symptom:** Responses take >5 seconds

**Solutions:**
1. Check network latency
   ```bash
   ping backend-server
   # Should be <50ms for local, <200ms for cloud
   ```

2. Monitor resource usage
   ```bash
   docker stats jarvis-backend
   # CPU should be <80%, Memory <500MB
   ```
3. Enable caching
   ```bash
   # .env
   REDIS_URL=redis://localhost:6379
   CACHE_TTL=3600
   ```

4. Reduce AI providers
   ```bash
   AI_SELECTION_STRATEGY=first  # Use first successful
   # Instead of waiting for all
   ```

### Memory Conflicts/Inconsistencies

**Symptom:** Different values from different storage sources

**Solutions:**
1. Force sync
   ```bash
   curl -X POST http://localhost:5000/api/memory/sync
   ```

2. Check consensus
   ```bash
   curl http://localhost:5000/api/memory/status
   ```

3. Manual backup
   ```bash
   curl -X POST http://localhost:5000/api/memory/backup
   ```

4. Restore from source
   ```bash
   curl -X POST http://localhost:5000/api/memory/restore \
     -d '{"source": "local"}'
   ```

## Debug Mode

Enable detailed logging:

```bash
# .env
DEBUG=true
LOG_LEVEL=DEBUG
```

View logs:

```bash
# Docker
docker logs -f jarvis-backend

# Local
tail -f logs/jarvis.log
```

## Performance Optimization

### Reduce Latency

```bash
# Use only fastest providers
AI_SELECTION_STRATEGY=first

# Enable caching
REDIS_URL=redis://localhost:6379
CACHE_TTL=3600

# Reduce timeout
API_TIMEOUT=15  # Down from 30
```

### Improve Reliability

```bash
# Increase replicas
WORKER_COUNT=8

# Add retry logic
MAX_RETRIES=3
RETRY_BACKOFF=1

# Better error handling
ERROR_RECOVERY_ENABLED=true
```

## Support

If issues persist:

1. Check logs: `docker logs jarvis-backend`
2. Check GitHub Issues: https://github.com/bjohannes90/jarvis-voice-assistant/issues
3. Create new issue with:
   - Error message (full traceback)
   - Steps to reproduce
   - System info (OS, Python version)
   - Relevant logs
