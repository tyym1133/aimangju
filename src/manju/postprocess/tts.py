import logging
import tempfile

import edge_tts

from manju.utils.ffmpeg import get_video_duration

logger = logging.getLogger(__name__)

# Map emotions/characters to voice names
VOICE_MAP = {
    "male_1": "zh-CN-YunxiNeural",
    "male_2": "zh-CN-YunjianNeural",
    "female_1": "zh-CN-XiaoxiaoNeural",
    "female_2": "zh-CN-XiaohanNeural",
    "narrator": "zh-CN-YunyangNeural",
}


async def generate_tts(text: str, voice: str = "zh-CN-XiaoxiaoNeural", output_path: str = "") -> tuple[str, float]:
    """Generate TTS audio file, return (path, duration_seconds)."""
    if not output_path:
        output_path = tempfile.mktemp(suffix=".mp3")
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_path)
    duration = get_video_duration(output_path)
    logger.info(f"TTS generated: {output_path} ({duration:.1f}s)")
    return output_path, duration


def assign_voices(characters: list[dict]) -> dict[str, str]:
    """Assign TTS voices to characters based on simple heuristics."""
    voices = list(VOICE_MAP.values())
    mapping = {}
    for i, char in enumerate(characters):
        mapping[char["id"]] = voices[i % len(voices)]
    return mapping
