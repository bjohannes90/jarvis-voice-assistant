"""Offline recognition for short voice notes. No cloud access or audio storage."""
import io
import struct
import wave

from pocketsphinx import Decoder

RATE = 16000
MAX_FRAMES = 15 * RATE


def pcm_frames(raw: bytes) -> bytes:
    """Accept only a bounded, complete mono PCM recording."""
    try:
        with wave.open(io.BytesIO(raw), "rb") as src:
            count = src.getnframes()
            if (src.getnchannels(), src.getsampwidth(), src.getframerate()) != (1, 2, RATE):
                raise ValueError("Expected 16 kHz mono 16-bit PCM WAV")
            if not 0 < count <= MAX_FRAMES:
                raise ValueError("Expected 1 to 240000 frames")
            pcm = src.readframes(count)
            if len(pcm) != count * 2:
                raise ValueError("Truncated WAV")
            return pcm
    except (wave.Error, EOFError, struct.error, RuntimeError, OSError, OverflowError) as exc:
        raise ValueError("Malformed WAV") from exc


def recognize(pcm: bytes) -> str:
    # Decoder state must never be shared by concurrent users or requests.
    # A language model can supply words even for pure digital silence.
    if not any(pcm):
        return ""
    decoder = Decoder(loglevel="ERROR")
    decoder.start_utt()
    decoder.process_raw(pcm, False, True)
    decoder.end_utt()
    hyp = decoder.hyp()
    return hyp.hypstr.strip() if hyp else ""
