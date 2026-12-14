import os
import tempfile
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class TranscriptionResult:
    text: str
    provider: str


class SpeechToTextProvider(Protocol):
    name: str

    def transcribe(self, audio_bytes: bytes, *, suffix: str = '.webm') -> TranscriptionResult: ...


class UnavailableSTTProvider:
    name = 'unavailable'

    def transcribe(self, audio_bytes: bytes, *, suffix: str = '.webm') -> TranscriptionResult:
        raise RuntimeError(
            'Server-side speech transcription is not enabled; use browser speech input or text chat.'
        )


class FasterWhisperSTTProvider:
    name = 'faster_whisper'

    def __init__(self, model_size: str = 'tiny') -> None:
        self.model_size = model_size

    def transcribe(self, audio_bytes: bytes, *, suffix: str = '.webm') -> TranscriptionResult:
        from faster_whisper import WhisperModel

        model = WhisperModel(self.model_size, device='cpu', compute_type='int8')
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(audio_bytes)
            tmp_path = tmp.name

        try:
            segments, _ = model.transcribe(tmp_path)
            transcript = ' '.join(seg.text.strip() for seg in segments).strip()
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

        return TranscriptionResult(text=transcript, provider=self.name)


def get_stt_provider() -> SpeechToTextProvider:
    """Return configured STT provider behind an abstraction (AGENT.md §3)."""
    backend = os.environ.get('COMPANION_STT_PROVIDER', '').strip().lower()
    if backend == 'faster_whisper':
        return FasterWhisperSTTProvider(
            model_size=os.environ.get('COMPANION_WHISPER_MODEL', 'tiny')
        )
    return UnavailableSTTProvider()
