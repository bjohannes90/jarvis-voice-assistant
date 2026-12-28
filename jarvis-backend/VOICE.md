# Private voice checks

Use the standard Gunicorn app behind trusted HTTPS or on loopback. Require a private API_KEY and send it as X-API-Key. Keep it out of logs and public URLs. Leave HA_ALLOWED_SCRIPTS empty for read-only use.

* GET /health only checks the process.
* GET /api/readiness uses one authenticated GET of the configured Home Assistant API root when a token exists. It never reads states, invokes scripts or bills a provider. The response distinguishes reachable, access_denied, unexpected_response, unavailable and unconfigured. Provider lists report local configuration only. A valid response can still describe a disconnected system.
* POST /api/query-audio accepts one multipart audio file. Use 16 kHz mono PCM WAV, signed 16-bit, up to 15 seconds. PocketSphinx runs locally with its bundled US English model. The default returns a transcript for review. No recording is saved by the app. Disable proxy body logging and buffering to disk.
* Only mode=query sends the transcript to AI_DEFAULT_PROVIDERS (default chatgpt). Only include_audio=true also sends the answer to TTS_PROVIDER. Both may incur charges. Recognition can be wrong. No transcript or AI result runs a script. For sensitive questions review the transcript before explicitly posting text to /api/query.
* POST /api/tts uses exactly one selected provider. A failed provider never forwards the text to another service. An optional speech failure on a query leaves the text answer available.

Run from jarvis-backend with dependencies installed. Use fictional recordings and an isolated environment.

```sh
python -m unittest discover -s tests
ffmpeg -v error -f lavfi -i "flite=text='what time is it':voice=slt" -ar 16000 -ac 1 sample.wav
```

On a local build with the flite filter, the synthetic WAV transcribed as “what time is it”. This checks the decoder and file format. Actual microphones, room acoustics, credentials, HA permissions and speaker playback require separate checks. MP3 and native phone M4A require conversion. A trusted client may send a PCM WAV or use the text endpoint after on-device dictation.
