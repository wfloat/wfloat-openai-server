from __future__ import annotations
import logging
import os
import threading
from dataclasses import dataclass
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field

from .core import EMOTIONS, SID_TO_VOICE_NAME, VOICE_NAME_TO_SID, VoiceSpec, parse_voice_spec

LOGGER = logging.getLogger('wfloat_openai_server')

QUOTE_SANITIZE_MAP = str.maketrans('', '', '"“”')


@dataclass
class Settings:
    model_name: str = os.getenv('WFLOAT_MODEL_NAME', 'wfloat/wfloat-tts')
    default_voice: str = os.getenv('WFLOAT_DEFAULT_VOICE', 'wise_elder_man')
    default_emotion: str = os.getenv('WFLOAT_DEFAULT_EMOTION', 'neutral')
    default_intensity: float = float(os.getenv('WFLOAT_DEFAULT_INTENSITY', '0.5'))


SETTINGS = Settings()


class SpeechRequest(BaseModel):
    model: str | None = 'wfloat-tts'
    input: str = Field(min_length=1)
    voice: str | None = None
    response_format: str = 'mp3'
    speed: float | None = 1.0
    sid: int | None = None
    emotion: str | None = None
    intensity: float | None = None


class WfloatEngine:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._model: Any | None = None
        self._load_lock = threading.Lock()
        self._generate_lock = threading.Lock()

    @property
    def loaded(self) -> bool:
        return self._model is not None

    def ensure_loaded(self) -> None:
        if self._model is not None:
            return

        with self._load_lock:
            if self._model is not None:
                return

            import wfloat

            LOGGER.info('Loading model %s using the local wfloat package', self.settings.model_name)
            self._model = wfloat.load(self.settings.model_name)

    def synthesize(self, request: SpeechRequest) -> tuple[bytes, str, VoiceSpec]:
        voice_spec = parse_voice_spec(
            request.voice,
            default_voice=self.settings.default_voice,
            default_emotion=self.settings.default_emotion,
            default_intensity=self.settings.default_intensity,
            sid=request.sid,
            emotion=request.emotion,
            intensity=request.intensity,
        )

        self.ensure_loaded()
        model = self._model
        if model is None:
            raise RuntimeError('Model failed to load')

        sanitized_text = sanitize_text_for_wfloat(request.input)

        with self._generate_lock:
            result = model.generate(
                text=sanitized_text,
                voice_id=voice_spec.voice_name,
                emotion=voice_spec.emotion,
                intensity=voice_spec.intensity,
                speed=request.speed,
            )

        return result.audio.wav_bytes(), 'audio/wav', voice_spec


def sanitize_text_for_wfloat(text: str) -> str:
    return text.translate(QUOTE_SANITIZE_MAP)


app = FastAPI(title='wfloat-tts OpenAI-compatible server')
engine = WfloatEngine(SETTINGS)


@app.get('/')
def root() -> dict[str, Any]:
    return {
        'service': 'wfloat-tts-openai-compatible',
        'endpoints': ['/health', '/voices', '/v1/models', '/v1/audio/speech'],
        'loaded': engine.loaded,
    }


@app.get('/health')
def health() -> dict[str, Any]:
    return {
        'ok': True,
        'loaded': engine.loaded,
        'default_voice': SETTINGS.default_voice,
        'default_emotion': SETTINGS.default_emotion,
        'default_intensity': SETTINGS.default_intensity,
        'model_name': SETTINGS.model_name,
    }


@app.get('/voices')
def voices() -> dict[str, Any]:
    data = []
    for name, sid in VOICE_NAME_TO_SID.items():
        data.append({
            'name': name,
            'sid': sid,
            'examples': [
                name,
                f'{name}:neutral:0.5',
                f'{name}:joy:0.8',
            ],
        })

    return {
        'voices': data,
        'emotions': sorted(EMOTIONS),
        'model_name': SETTINGS.model_name,
        'default_voice': SETTINGS.default_voice,
        'default_emotion': SETTINGS.default_emotion,
        'default_intensity': SETTINGS.default_intensity,
    }


@app.get('/v1/models')
def models() -> dict[str, Any]:
    return {
        'object': 'list',
        'data': [
            {
                'id': 'wfloat-tts',
                'object': 'model',
                'owned_by': 'Wfloat',
            },
        ],
    }


@app.post('/v1/audio/speech')
def create_speech(request: SpeechRequest) -> Response:
    if not request.input.strip():
        raise HTTPException(status_code=400, detail='input must not be empty')

    try:
        audio_bytes, media_type, voice_spec = engine.synthesize(request)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except ModuleNotFoundError as error:
        raise HTTPException(
            status_code=500,
            detail=f'Missing dependency: {error.name}. Install requirements and wfloat-python first.',
        ) from error
    except Exception as error:
        LOGGER.exception('Speech generation failed')
        raise HTTPException(status_code=500, detail=f'Speech generation failed: {error}') from error

    headers = {
        'X-Wfloat-Voice': voice_spec.voice_name,
        'X-Wfloat-Sid': str(voice_spec.sid),
        'X-Wfloat-Emotion': voice_spec.emotion,
        'X-Wfloat-Intensity': str(voice_spec.intensity),
    }
    return Response(content=audio_bytes, media_type=media_type, headers=headers)


@app.exception_handler(HTTPException)
async def http_exception_handler(_, exc: HTTPException) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={'error': {'message': exc.detail}})
