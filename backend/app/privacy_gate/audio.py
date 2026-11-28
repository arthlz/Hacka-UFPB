"""A fala do professor vira texto dentro do processo. O áudio fica só na memória."""

import io
from dataclasses import dataclass
from importlib.util import find_spec
from threading import Lock

from app.common import ApiProblem
from app.privacy_gate.pdf_extractor import MAX_BYTES

MAX_SECONDS = 300
RATE = 16000


@dataclass(frozen=True)
class Speech:
    text: str  # transcrição crua: passa pelo scrub antes de qualquer outro uso
    duration_s: float
    language: str
    transcriber: str


def check_audio(data):
    if len(data) > MAX_BYTES:
        raise ApiProblem(413, "PAYLOAD_TOO_LARGE", "O limite é 15 MB por arquivo.")
    # WebM, Ogg, MP3 com ID3, FLAC, WAV, MP4/M4A e quadro MPEG sem cabeçalho.
    known = (
        data.startswith((b"\x1a\x45\xdf\xa3", b"OggS", b"ID3", b"fLaC"))
        or (data[:4] == b"RIFF" and data[8:12] == b"WAVE")
        or data[4:8] == b"ftyp"
        or (len(data) > 1 and data[0] == 0xFF and data[1] & 0xE0 == 0xE0)
    )
    if not known:
        raise ApiProblem(
            415,
            "UNSUPPORTED_MEDIA_TYPE",
            "Envie o áudio em WebM, Ogg, MP3, M4A ou WAV.",
        )


def decode(data):
    """Áudio em mono a 16 kHz, lido da memória. Para ao passar do limite de duração."""
    import av
    import numpy

    chunks, total = [], 0
    with av.open(io.BytesIO(data), mode="r") as container:
        resampler = av.AudioResampler(format="s16", layout="mono", rate=RATE)
        frames = (
            out
            for frame in (*container.decode(audio=0), None)
            for out in resampler.resample(frame)
        )
        for frame in frames:
            chunk = frame.to_ndarray().reshape(-1)
            total += chunk.size
            # Um arquivo pequeno pode esconder horas de áudio comprimido.
            if total > MAX_SECONDS * RATE:
                raise ApiProblem(
                    413, "PAYLOAD_TOO_LARGE", "Grave até 5 minutos por relato."
                )
            chunks.append(chunk)
    if not total:
        raise ValueError("sem amostras")
    return numpy.concatenate(chunks).astype(numpy.float32) / 32768


class WhisperTranscriber:
    """Whisper local via faster-whisper, instalado com o extra `audio`."""

    def __init__(self, model="small"):
        self.model, self._engine, self._lock = model, None, Lock()

    @property
    def name(self):
        return f"whisper:{self.model}"

    @property
    def available(self):
        return find_spec("faster_whisper") is not None

    def load(self):
        if self._engine is None:
            if not self.available:
                raise ApiProblem(
                    503,
                    "TRANSCRIBER_UNAVAILABLE",
                    "A transcrição local não está instalada neste servidor. "
                    "Envie o relato por texto.",
                )
            from faster_whisper import WhisperModel

            self._engine = WhisperModel(self.model, device="cpu", compute_type="int8")
        return self._engine

    def transcribe(self, data):
        check_audio(data)
        # Uma fala por vez: a CPU é a mesma que atende a API.
        with self._lock:
            engine = self.load()
            try:
                samples = decode(data)
                segments, info = engine.transcribe(
                    samples,
                    language="pt",
                    vad_filter=True,
                    condition_on_previous_text=False,
                )
                text = " ".join(segment.text.strip() for segment in segments).strip()
            except ApiProblem:
                raise
            except Exception:
                raise ApiProblem(
                    422,
                    "PRIVACY_GATE_FAILED",
                    "Não foi possível ler o áudio. Grave de novo ou envie o relato por texto.",
                ) from None
        if not text:
            raise ApiProblem(
                422,
                "PRIVACY_GATE_FAILED",
                "Não há fala reconhecível no áudio. Grave de novo ou envie o relato por texto.",
            )
        return Speech(text, samples.size / RATE, info.language, self.name)
