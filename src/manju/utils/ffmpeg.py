import json
import logging
import subprocess

logger = logging.getLogger(__name__)


def get_video_duration(path: str) -> float:
    """获取视频时长（秒）。"""
    result = subprocess.run(
        [
            "ffprobe", "-v", "quiet", "-print_format", "json",
            "-show_format", path,
        ],
        capture_output=True,
        text=True,
    )
    data = json.loads(result.stdout)
    return float(data["format"]["duration"])


def get_video_resolution(path: str) -> str:
    """获取视频分辨率，如 '1080x1920'。"""
    result = subprocess.run(
        [
            "ffprobe", "-v", "quiet", "-print_format", "json",
            "-show_streams", "-select_streams", "v:0", path,
        ],
        capture_output=True,
        text=True,
    )
    stream = json.loads(result.stdout)["streams"][0]
    return f"{stream['width']}x{stream['height']}"


def extract_frame(video_path: str, output_path: str, timestamp: float = 1.0) -> str:
    """从视频中截取一帧作为封面图。"""
    subprocess.run(
        [
            "ffmpeg", "-y", "-ss", str(timestamp),
            "-i", video_path, "-frames:v", "1", "-q:v", "2", output_path,
        ],
        check=True,
        capture_output=True,
    )
    return output_path


def extract_best_frame(video_path: str, output_path: str) -> str:
    """截取视频中画面质量最好的一帧（用于封面）。使用thumbnail滤镜。"""
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", video_path,
            "-vf", "thumbnail=300", "-frames:v", "1", "-q:v", "2", output_path,
        ],
        check=True,
        capture_output=True,
    )
    return output_path
