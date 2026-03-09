import tempfile


def generate_ass_subtitle(frames: list[dict], output_path: str = "",
                          tts_durations: dict[int, float] | None = None) -> str:
    """Generate ASS subtitle file from storyboard frames.

    Args:
        frames: list of frame dicts with dialogue, duration, frame_id
        tts_durations: {frame_id: actual_tts_duration} for precise timing
    """
    if not output_path:
        output_path = tempfile.mktemp(suffix=".ass")

    header = """[Script Info]
Title: Manju Subtitle
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Microsoft YaHei,60,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,2,30,30,60,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    durations = tts_durations or {}
    events = []
    current_time = 0.0
    for frame in frames:
        dialogue = frame.get("dialogue", "")
        fid = frame.get("frame_id", 0)
        # 使用实际 TTS 时长（如果有），否则用帧时长
        frame_dur = durations.get(fid, frame.get("duration", 5.0))
        if dialogue:
            start = _format_time(current_time)
            end = _format_time(current_time + frame_dur)
            events.append(f"Dialogue: 0,{start},{end},Default,,0,0,0,,{dialogue}")
        current_time += frame_dur

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(header)
        f.write("\n".join(events))

    return output_path


def _format_time(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = seconds % 60
    return f"{h}:{m:02d}:{s:05.2f}"
