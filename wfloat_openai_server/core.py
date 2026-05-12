from __future__ import annotations

from dataclasses import dataclass

VOICE_NAME_TO_SID = {
    'skilled_hero_man': 0,
    'skilled_hero_woman': 1,
    'fun_hero_man': 2,
    'fun_hero_woman': 3,
    'strong_hero_man': 4,
    'strong_hero_woman': 5,
    'mad_scientist_man': 6,
    'mad_scientist_woman': 7,
    'clever_villain_man': 8,
    'clever_villain_woman': 9,
    'narrator_man': 10,
    'narrator_woman': 11,
    'wise_elder_man': 12,
    'wise_elder_woman': 13,
    'outgoing_anime_man': 14,
    'outgoing_anime_woman': 15,
    'scary_villain_man': 16,
    'scary_villain_woman': 17,
    'news_reporter_man': 18,
    'news_reporter_woman': 19,
}

SID_TO_VOICE_NAME = {sid: name for name, sid in VOICE_NAME_TO_SID.items()}

EMOTIONS = {
    'neutral',
    'joy',
    'sadness',
    'anger',
    'fear',
    'surprise',
    'dismissive',
    'confusion',
}


@dataclass(frozen=True)
class VoiceSpec:
    voice_name: str
    sid: int
    emotion: str
    intensity: float


def clamp_intensity(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


def resolve_voice_name_or_sid(raw: str | None, default_voice: str) -> tuple[str, int]:
    if raw is None or not raw.strip():
        raw = default_voice

    candidate = raw.strip()

    if candidate.isdigit():
        sid = int(candidate)
        if sid not in SID_TO_VOICE_NAME:
            raise ValueError(f'Unknown sid: {sid}')
        return SID_TO_VOICE_NAME[sid], sid

    if candidate not in VOICE_NAME_TO_SID:
        raise ValueError(f'Unknown voice: {candidate}')

    return candidate, VOICE_NAME_TO_SID[candidate]


def parse_voice_spec(
    voice: str | None,
    *,
    default_voice: str,
    default_emotion: str,
    default_intensity: float,
    sid: int | None = None,
    emotion: str | None = None,
    intensity: float | None = None,
) -> VoiceSpec:
    if default_voice not in VOICE_NAME_TO_SID:
        raise ValueError(f'Unknown default voice: {default_voice}')
    if default_emotion not in EMOTIONS:
        raise ValueError(f'Unknown default emotion: {default_emotion}')

    base_voice = voice.strip() if voice else default_voice
    parts = [part.strip() for part in base_voice.split(':')]
    parts = [part for part in parts if part]

    parsed_voice = parts[0] if parts else default_voice
    parsed_emotion = parts[1] if len(parts) > 1 else default_emotion
    parsed_intensity = parts[2] if len(parts) > 2 else default_intensity

    if sid is not None:
        resolved_sid = int(sid)
        if resolved_sid not in SID_TO_VOICE_NAME:
            raise ValueError(f'Unknown sid: {resolved_sid}')
        resolved_voice_name = SID_TO_VOICE_NAME[resolved_sid]
    else:
        resolved_voice_name, resolved_sid = resolve_voice_name_or_sid(parsed_voice, default_voice)

    resolved_emotion = (emotion or parsed_emotion or default_emotion).strip()
    if resolved_emotion not in EMOTIONS:
        raise ValueError(f'Unknown emotion: {resolved_emotion}')

    if intensity is not None:
        resolved_intensity = clamp_intensity(intensity)
    else:
        resolved_intensity = clamp_intensity(parsed_intensity)

    return VoiceSpec(
        voice_name=resolved_voice_name,
        sid=resolved_sid,
        emotion=resolved_emotion,
        intensity=resolved_intensity,
    )

