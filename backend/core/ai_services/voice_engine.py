"""
SHADON — Voice Engine
Speech-to-Text: OpenAI Whisper (local)
Text-to-Speech: pyttsx3 (offline) or Coqui TTS
Wake Word: keyword detection in transcript
"""
import io
import os
import tempfile
import uuid
from pathlib import Path

# STT: Faster Whisper (better Python 3.12 support)
try:
    from faster_whisper import WhisperModel
    WHISPER_MODEL = WhisperModel("base", device="cpu", compute_type="int8")
    WHISPER_AVAILABLE = True
    print("[Voice] Faster Whisper loaded: base model")
except ImportError:
    WHISPER_AVAILABLE = False
    print("[Voice] WARNING: faster-whisper not installed. Run: pip install faster-whisper")

# TTS: pyttsx3 (offline, free)
try:
    import pyttsx3
    PYTTSX3_AVAILABLE = True
    print("[Voice] pyttsx3 TTS loaded")
except Exception:
    PYTTSX3_AVAILABLE = False
    print("[Voice] WARNING: pyttsx3 not available")

AUDIO_OUTPUT_DIR = Path("static/audio")
AUDIO_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

WAKE_WORDS = ["hey shadon", "shadon", "hey shadow"]


class VoiceEngine:
    def __init__(self):
        self.whisper = WHISPER_MODEL if WHISPER_AVAILABLE else None

    def transcribe(self, audio_bytes: bytes) -> str:
        """
        Convert audio bytes to text using Faster Whisper.
        Returns cleaned transcript.
        """
        if not self.whisper:
            return "[Whisper not available]"

        # Write to temp file
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp.write(audio_bytes)
            tmp_path = tmp.name

        try:
            segments, info = self.whisper.transcribe(tmp_path, language="en")
            transcript = " ".join(segment.text for segment in segments).strip()
            return transcript
        except Exception as e:
            return f"[Transcription error: {str(e)}]"
        finally:
            os.unlink(tmp_path)

    def detect_wake_word(self, transcript: str) -> bool:
        """Check if transcript contains a wake word."""
        t = transcript.lower().strip()
        return any(w in t for w in WAKE_WORDS)

    def strip_wake_word(self, transcript: str) -> str:
        """Remove wake word from transcript to get the command."""
        t = transcript.lower()
        for w in WAKE_WORDS:
            t = t.replace(w, "").strip()
        # Clean punctuation artifacts
        t = t.lstrip(",. ").strip()
        return t

    def synthesize(self, text: str) -> str:
        """
        Convert text to speech, save to file, return file path.
        Note: pyttsx3.runAndWait() is blocking, so we create a new engine instance per call.
        """
        # Clean text for speech (remove markdown)
        clean = text.replace("**", "").replace("*", "").replace("#", "").replace("`", "")
        clean = clean.replace("Processing your request...", "").replace("Analysis complete.", "").strip()

        filename = f"shadon_{uuid.uuid4().hex[:8]}.wav"
        output_path = AUDIO_OUTPUT_DIR / filename

        if PYTTSX3_AVAILABLE:
            try:
                # Create a fresh engine instance for this synthesis to avoid blocking issues
                tts = pyttsx3.init()
                tts.setProperty("rate", 165)
                tts.setProperty("volume", 0.9)
                voices = tts.getProperty("voices")
                if voices:
                    tts.setProperty("voice", voices[0].id)
                tts.save_to_file(clean, str(output_path))
                tts.runAndWait()
                return str(output_path)
            except Exception as e:
                print(f"[Voice] TTS error: {e}")

        return str(output_path)

    def process_voice_command(self, audio_bytes: bytes) -> dict:
        """
        Full pipeline: audio bytes → transcript → detect wake → extract command.
        Returns: {"transcript": str, "command": str, "wake_detected": bool}
        """
        transcript = self.transcribe(audio_bytes)
        wake_detected = self.detect_wake_word(transcript)
        command = self.strip_wake_word(transcript) if wake_detected else transcript

        return {
            "transcript": transcript,
            "command": command,
            "wake_detected": wake_detected,
        }
