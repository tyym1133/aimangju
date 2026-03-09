import asyncio
import logging
import uuid

from sqlalchemy import select

from manju.config import settings
from manju.core.orchestrator import advance_project, transition_project
from manju.core.state_machine import ProjectStatus
from manju.db import async_session
from manju.models import Project, Script, VideoSegment
from manju.utils import project_log
from manju.video.adapters.kling import KlingAdapter
from manju.video.adapters.runway import RunwayAdapter
from manju.video.adapters.seedance import SeedanceAdapter
from manju.video.base import GenerationRequest, GenerationStatus
from manju.video.factory import VideoGeneratorFactory

logger = logging.getLogger(__name__)

# Register all adapters
VideoGeneratorFactory.register(KlingAdapter())
VideoGeneratorFactory.register(SeedanceAdapter())
VideoGeneratorFactory.register(RunwayAdapter())


async def _submit_with_fallback(request: GenerationRequest) -> tuple[str, str]:
    """提交生成任务，主模型失败时降级到备用模型。返回 (task_id, generator_name)。"""
    primary = settings.video_generator_primary
    fallback = settings.video_generator_fallback

    for name in [primary, fallback]:
        if not name:
            continue
        try:
            gen = VideoGeneratorFactory.get(name)
            task_id = await gen.submit_generation(request)
            return task_id, name
        except Exception:
            logger.warning(f"视频生成器 {name} 提交失败，尝试降级", exc_info=True)

    raise RuntimeError(f"所有视频生成器均失败 (primary={primary}, fallback={fallback})")


async def run_video_generation(project_id: str):
    pid = uuid.UUID(project_id)
    async with async_session() as db:
        project = await db.get(Project, pid)
        if not project:
            return

        await transition_project(db, pid, ProjectStatus.VIDEO_GENERATING)
        vcfg = project.video_config or {}
        project_log.log(project_id, f"开始生成视频... 模型={vcfg.get('model_name', 'kling-v2-master')} 模式={vcfg.get('mode', 'std')} 时长={vcfg.get('duration', 5)}s 比例={vcfg.get('aspect_ratio', '9:16')}")

        try:
            result = await db.execute(
                select(Script).where(Script.project_id == pid).order_by(Script.version.desc()).limit(1)
            )
            script = result.scalar_one()

            char_map = {c["id"]: c["appearance"] for c in script.characters}

            # 第一步：为每个角色生成参考图（text2image）
            char_ref_images: dict[str, str] = {}
            kling = KlingAdapter()
            project_log.log(project_id, f"生成角色参考图... ({len(script.characters)}个角色)")
            for char in script.characters:
                cid = char["id"]
                appearance = char["appearance"]
                style_hint = f", {script.style} style" if script.style else ""
                img_prompt = f"Portrait, front-facing, half-body shot of: {appearance}{style_hint}. High quality, clear face, neutral background."
                try:
                    task_id = await kling.submit_text2image(img_prompt, aspect_ratio="1:1")
                    project_log.log(project_id, f"角色{char['name']}({cid}) 参考图生成中...")
                    # Poll for completion
                    for poll_i in range(120):  # max 10 min
                        img_result = await kling.poll_text2image(task_id)
                        if img_result.status == GenerationStatus.COMPLETED and img_result.video_url:
                            char_ref_images[cid] = img_result.video_url
                            project_log.log(project_id, f"角色{char['name']} 参考图完成")
                            break
                        elif img_result.status == GenerationStatus.FAILED:
                            project_log.log(project_id, f"角色{char['name']} 参考图失败: {img_result.error}")
                            break
                        await asyncio.sleep(5)
                except Exception as e:
                    project_log.log(project_id, f"角色{char['name']} 参考图生成异常: {e}，该角色帧将使用t2v")

            project_log.log(project_id, f"参考图完成: {len(char_ref_images)}/{len(script.characters)}个角色")

            # 第二步：逐帧生成视频
            segments: list[VideoSegment] = []
            total_frames = len(script.frames)
            for fi, frame in enumerate(script.frames):
                char_descs = ", ".join(
                    char_map[cid] for cid in frame["character_ids"] if cid in char_map
                )
                prompt = frame["scene_description"]
                if char_descs:
                    prompt += f". Characters: {char_descs}"
                if script.style:
                    prompt += f". Style: {script.style}"

                # 选择该帧第一个有参考图的角色
                ref_image = None
                for cid in frame.get("character_ids", []):
                    if cid in char_ref_images:
                        ref_image = char_ref_images[cid]
                        break

                request = GenerationRequest(
                    prompt=prompt,
                    duration=float(vcfg.get("duration", frame.get("duration", 5))),
                    aspect_ratio=vcfg.get("aspect_ratio", "9:16"),
                    reference_image_url=ref_image,
                    style=script.style,
                    model_name=vcfg.get("model_name"),
                    mode=vcfg.get("mode"),
                )

                task_id, gen_name = None, None
                use_i2v = ref_image is not None
                for attempt in range(settings.video_generation_max_retries):
                    try:
                        if use_i2v:
                            gen = VideoGeneratorFactory.get(settings.video_generator_primary)
                            task_id = await gen.submit_image2video(
                                prompt=request.prompt,
                                image_url=ref_image,
                                duration="10" if request.duration > 5 else "5",
                                aspect_ratio=request.aspect_ratio,
                                model_name=request.model_name,
                                mode=request.mode,
                            )
                            gen_name = gen.name
                        else:
                            task_id, gen_name = await _submit_with_fallback(request)
                        break
                    except Exception:
                        if attempt == settings.video_generation_max_retries - 1:
                            raise
                        await asyncio.sleep(10 * (attempt + 1))

                seg = VideoSegment(
                    project_id=pid,
                    frame_index=frame["frame_id"],
                    generator_name=gen_name,
                    external_task_id=task_id,
                    status="submitted",
                )
                db.add(seg)
                await db.commit()
                segments.append(seg)
                project_log.log(project_id, f"帧{frame['frame_id']} 已提交 ({gen_name}, {'i2v' if use_i2v else 't2v'}) [{fi+1}/{total_frames}]，等待生成中（通常需要2-5分钟）...")

                # 串行模式：等当前帧完成再提交下一帧（避免并发限制）
                poll_count = 0
                for _ in range(240):  # 最多等20分钟
                    gen = VideoGeneratorFactory.get(seg.generator_name)
                    poll_result = await (gen.poll_image2video(seg.external_task_id) if use_i2v else gen.poll_status(seg.external_task_id))
                    poll_count += 1
                    if poll_count % 12 == 0:  # 每分钟报告一次
                        project_log.log(project_id, f"帧{seg.frame_index} 仍在生成中... 已等待{poll_count * 5}秒")
                    if poll_result.status == GenerationStatus.COMPLETED:
                        seg.status = "completed"
                        seg.video_url = poll_result.video_url
                        seg.extra_data = poll_result.metadata
                        project_log.log(project_id, f"帧{seg.frame_index} 生成完成 [{fi+1}/{total_frames}]")
                        break
                    elif poll_result.status == GenerationStatus.FAILED:
                        seg.status = "failed"
                        seg.extra_data = {"error": poll_result.error}
                        project_log.log(project_id, f"帧{seg.frame_index} 生成失败: {poll_result.error}")
                        break
                    await asyncio.sleep(5)
                await db.commit()

            failed = [s for s in segments if s.status != "completed"]
            if failed:
                project_log.log(project_id, f"{len(failed)}/{len(segments)} 视频片段生成失败")
                raise RuntimeError(f"{len(failed)}/{len(segments)} 视频片段生成失败")

            project_log.log(project_id, "所有视频片段生成完成")
            await transition_project(db, pid, ProjectStatus.VIDEO_SEGMENTS_READY)
            await advance_project(db, pid)

        except Exception as e:
            logger.exception(f"视频生成失败: {pid}")
            project_log.log(project_id, f"视频生成失败: {e}")
            await transition_project(db, pid, ProjectStatus.FAILED, str(e))
