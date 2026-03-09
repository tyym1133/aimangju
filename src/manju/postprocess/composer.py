import logging
import subprocess
import tempfile

logger = logging.getLogger(__name__)


def concat_videos(video_paths: list[str], output_path: str = "") -> str:
    """Concatenate video/audio segments using FFmpeg."""
    if not output_path:
        output_path = tempfile.mktemp(suffix=".mp4")

    list_file = tempfile.mktemp(suffix=".txt")
    with open(list_file, "w") as f:
        for p in video_paths:
            f.write(f"file '{p}'\n")

    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", list_file, "-c", "copy", output_path],
        check=True,
        capture_output=True,
    )
    return output_path


def concat_audio(audio_paths: list[str], output_path: str = "") -> str:
    """Concatenate audio files using FFmpeg."""
    if not output_path:
        output_path = tempfile.mktemp(suffix=".mp3")

    list_file = tempfile.mktemp(suffix=".txt")
    with open(list_file, "w") as f:
        for p in audio_paths:
            f.write(f"file '{p}'\n")

    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", list_file, "-c", "copy", output_path],
        check=True,
        capture_output=True,
    )
    return output_path


def add_audio_and_subtitles(
    video_path: str,
    audio_path: str | None,
    subtitle_path: str | None,
    bgm_path: str | None = None,
    output_path: str = "",
) -> str:
    """Overlay audio, subtitles, and BGM onto video."""
    if not output_path:
        output_path = tempfile.mktemp(suffix=".mp4")

    cmd = ["ffmpeg", "-y", "-i", video_path]
    if audio_path:
        cmd.extend(["-i", audio_path])
    if bgm_path:
        cmd.extend(["-i", bgm_path])

    # Build filter_complex for all processing
    filters = []
    audio_out = None

    # Audio mixing
    if audio_path and bgm_path:
        filters.append("[2:a]volume=0.3[bgm]")
        filters.append("[1:a][bgm]amix=inputs=2[aout]")
        audio_out = "[aout]"
    elif audio_path:
        audio_out = "1:a"

    # Subtitle filter (applied to video stream)
    vf = f"ass={subtitle_path}" if subtitle_path else None

    if filters:
        cmd.extend(["-filter_complex", ";".join(filters)])

    if vf:
        cmd.extend(["-vf", vf])

    cmd.extend(["-map", "0:v"])
    if audio_out:
        cmd.extend(["-map", f"[{audio_out}]" if audio_out.startswith("[") else audio_out])

    cmd.extend(["-c:v", "libx264", "-c:a", "aac", "-shortest", output_path])

    logger.info(f"FFmpeg: {' '.join(cmd)}")
    subprocess.run(cmd, check=True, capture_output=True)
    return output_path


def add_subtitles_only(video_path: str, subtitle_path: str | None, output_path: str = "") -> str:
    """Overlay subtitles onto video without changing audio."""
    if not subtitle_path:
        return video_path
    if not output_path:
        output_path = tempfile.mktemp(suffix=".mp4")
    cmd = [
        "ffmpeg", "-y", "-i", video_path,
        "-vf", f"ass={subtitle_path}",
        "-c:a", "copy", "-c:v", "libx264",
        output_path,
    ]
    logger.info(f"FFmpeg subtitles: {' '.join(cmd)}")
    subprocess.run(cmd, check=True, capture_output=True)
    return output_path
