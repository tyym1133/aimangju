import asyncio
import logging
import shutil
import tempfile
import uuid
from pathlib import Path

import httpx
from sqlalchemy import select

from manju.config import settings
from manju.core.orchestrator import transition_project
from manju.core.state_machine import ProjectStatus
from manju.db import async_session
from manju.models import FinalVideo, Project, Script, VideoSegment
from manju.postprocess.composer import add_subtitles_only, concat_videos
from manju.postprocess.subtitle import generate_ass_subtitle
from manju.postprocess.tts import assign_voices, generate_tts
from manju.utils import project_log
from manju.video.adapters.kling import KlingAdapter
from manju.video.base import GenerationStatus

logger = logging.getLogger(__name__)

MEDIA_DIR = Path(__file__).resolve().parents[3] / "media"


async def _upload_to_media(local_path: str, suffix: str = ".mp3") -> str:
    """Copy file to media dir and return a publicly accessible URL."""
    MEDIA_DIR.mkdir(exist_ok=True)
    filename = f"tts_{uuid.uuid4().hex[:8]}{suffix}"
    dest = MEDIA_DIR / filename
    shutil.copy2(local_path, dest)
    # Return full URL that Kling API can access — needs to be a public URL
    # For local dev, use OSS if configured; otherwise fall back to local path
    if settings.oss_access_key_id and settings.oss_access_key_secret:
        from manju.utils.storage import upload_file
        oss_key = f"tts/{filename}"
        return upload_file(local_path, oss_key)
    # Local dev fallback: serve via FastAPI /media/
    return f"/media/{filename}"


async def _download_video(url: str) -> str:
    """Download a video URL to a temp file."""
    tmp = tempfile.mktemp(suffix=".mp4")
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, timeout=120)
        with open(tmp, "wb") as f:
            f.write(resp.content)
    return tmp


async def run_post_processing(project_id: str):
    pid = uuid.UUID(project_id)
    async with async_session() as db:
        project = await db.get(Project, pid)
        if not project:
            return

        await transition_project(db, pid, ProjectStatus.POST_PROCESSING)
        project_log.log(project_id, "开始后期合成...")

        try:
            script = (
                await db.execute(
                    select(Script).where(Script.project_id == pid).order_by(Script.version.desc()).limit(1)
                )
            ).scalar_one()

            segments = (
                await db.execute(
                    select(VideoSegment)
                    .where(VideoSegment.project_id == pid, VideoSegment.status == "completed")
                    .order_by(VideoSegment.frame_index)
                )
            ).scalars().all()

            # Build frame_id -> segment mapping
            seg_map = {seg.frame_index: seg for seg in segments}

            # Assign voices to characters
            voice_map = assign_voices(script.characters)

            # Per-frame processing: TTS + lip-sync
            final_video_paths = []
            tts_durations: dict[int, float] = {}
            kling = KlingAdapter() if settings.enable_lip_sync else None

            for fi, frame in enumerate(script.frames):
                fid = frame.get("frame_id", fi)
                seg = seg_map.get(fid)
                if not seg or not seg.video_url:
                    project_log.log(project_id, f"帧{fid} 无视频，跳过")
                    continue

                dialogue = frame.get("dialogue", "")

                if dialogue and settings.enable_lip_sync and kling:
                    # 1. Generate TTS
                    char_ids = frame.get("character_ids", [])
                    voice = voice_map.get(char_ids[0]) if char_ids else "zh-CN-XiaoxiaoNeural"
                    project_log.log(project_id, f"帧{fid} 生成配音...")
                    tts_path, tts_dur = await generate_tts(dialogue, voice)
                    tts_durations[fid] = tts_dur

                    # 2. Upload TTS audio to accessible URL
                    audio_url = await _upload_to_media(tts_path)
                    if audio_url.startswith("/media/"):
                        # Local path — lip-sync API needs public URL, use OSS
                        project_log.log(project_id, f"帧{fid} 警告: 无OSS配置，lip-sync需要公网可访问的音频URL，跳过lip-sync")
                        # Fallback: download video, use it as-is
                        video_path = await _download_video(seg.video_url)
                        final_video_paths.append(video_path)
                        continue

                    # 3. Submit lip-sync task
                    project_log.log(project_id, f"帧{fid} 提交口型同步...")
                    try:
                        ls_task_id = await kling.submit_lip_sync(seg.video_url, audio_url)
                    except Exception as e:
                        project_log.log(project_id, f"帧{fid} lip-sync提交失败: {e}，使用原视频")
                        video_path = await _download_video(seg.video_url)
                        final_video_paths.append(video_path)
                        continue

                    # 4. Poll lip-sync result
                    project_log.log(project_id, f"帧{fid} 等待口型同步完成...")
                    lip_video_url = None
                    for poll_i in range(240):
                        result = await kling.poll_lip_sync(ls_task_id)
                        if poll_i > 0 and poll_i % 12 == 0:
                            project_log.log(project_id, f"帧{fid} lip-sync仍在处理... 已等待{poll_i * 5}秒")
                        if result.status == GenerationStatus.COMPLETED:
                            lip_video_url = result.video_url
                            break
                        elif result.status == GenerationStatus.FAILED:
                            project_log.log(project_id, f"帧{fid} lip-sync失败: {result.error}，使用原视频")
                            break
                        await asyncio.sleep(5)

                    if lip_video_url:
                        project_log.log(project_id, f"帧{fid} 口型同步完成")
                        video_path = await _download_video(lip_video_url)
                    else:
                        video_path = await _download_video(seg.video_url)
                    final_video_paths.append(video_path)
                else:
                    # No dialogue or lip-sync disabled — use original video
                    video_path = await _download_video(seg.video_url)
                    final_video_paths.append(video_path)
                    # Still generate TTS for audio track if there's dialogue
                    if dialogue:
                        char_ids = frame.get("character_ids", [])
                        voice = voice_map.get(char_ids[0]) if char_ids else "zh-CN-XiaoxiaoNeural"
                        _, tts_dur = await generate_tts(dialogue, voice)
                        tts_durations[fid] = tts_dur

            if not final_video_paths:
                raise RuntimeError("没有可用的视频片段")

            # Concat all videos
            project_log.log(project_id, "拼接视频片段...")
            concat_path = concat_videos(final_video_paths)

            # Generate subtitle with actual TTS durations
            project_log.log(project_id, "生成字幕...")
            sub_path = generate_ass_subtitle(script.frames, tts_durations=tts_durations)

            # Overlay subtitles (audio already baked in by lip-sync, or no audio for non-dialogue frames)
            project_log.log(project_id, "合成最终视频...")
            if not settings.enable_lip_sync:
                # Old flow: need to add TTS audio track
                tts_parts = []
                for frame in script.frames:
                    dialogue = frame.get("dialogue", "")
                    if dialogue:
                        char_ids = frame.get("character_ids", [])
                        voice = voice_map.get(char_ids[0]) if char_ids else "zh-CN-XiaoxiaoNeural"
                        path, _ = await generate_tts(dialogue, voice)
                        tts_parts.append(path)
                from manju.postprocess.composer import concat_audio, add_audio_and_subtitles
                tts_path = concat_audio(tts_parts) if tts_parts else None
                final_path = add_audio_and_subtitles(concat_path, tts_path, sub_path)
            else:
                # Lip-sync flow: audio already in video, just add subtitles
                final_path = add_subtitles_only(concat_path, sub_path)

            # Copy to media directory
            MEDIA_DIR.mkdir(exist_ok=True)
            filename = f"{project_id}_{uuid.uuid4().hex[:8]}.mp4"
            dest = MEDIA_DIR / filename
            shutil.copy2(final_path, dest)

            final = FinalVideo(
                project_id=pid,
                video_url=f"/media/{filename}",
            )
            db.add(final)
            project_log.log(project_id, "后期合成完成！")
            await transition_project(db, pid, ProjectStatus.FINAL_PENDING_REVIEW)

        except Exception as e:
            logger.exception(f"Post-processing failed for {pid}")
            project_log.log(project_id, f"后期合成失败: {e}")
            await transition_project(db, pid, ProjectStatus.FAILED, str(e))
