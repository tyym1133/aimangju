"""
端到端测试脚本 — 验证完整pipeline流转。
直接操作数据库，不依赖外部API（Celery/LLM/视频生成）。

用法: python -m tests.e2e_test
"""
import asyncio
import uuid
import sys

from manju.db import async_session, engine
from manju.models import Base, ContentInsight, Hotspot, Project, Script, VideoSegment, FinalVideo, PublishRecord
from manju.core.state_machine import ProjectStatus, can_transition, REVIEW_GATES
from manju.core.orchestrator import transition_project


async def run():
    print("=" * 60)
    print("Manju 端到端测试")
    print("=" * 60)

    async with async_session() as db:
        # 1. 模拟热点入库
        print("\n[1] 创建热点...")
        hotspot = Hotspot(
            title="测试热点：AI技术突破引发全民讨论",
            source="weibo",
            source_url="https://weibo.com/test",
            heat_index=500000,
            cross_platform_count=3,
            content_score=8.5,
            score=12.75,
            simhash=str(uuid.uuid4().int)[:16],
        )
        db.add(hotspot)
        await db.commit()
        await db.refresh(hotspot)
        print(f"    热点ID: {hotspot.id}")
        print(f"    标题: {hotspot.title}")
        print(f"    综合分: {hotspot.score}")

        # 2. 创建项目
        print("\n[2] 创建项目...")
        project = Project(hotspot_id=hotspot.id, status=ProjectStatus.HOTSPOT_DETECTED.value)
        db.add(project)
        await db.commit()
        await db.refresh(project)
        pid = project.id
        print(f"    项目ID: {pid}")
        print(f"    状态: {project.status}")

        # 3. 模拟脚本生成
        print("\n[3] 模拟脚本生成...")
        await transition_project(db, pid, ProjectStatus.SCRIPT_GENERATING)
        print(f"    状态 -> {ProjectStatus.SCRIPT_GENERATING.value}")

        script = Script(
            project_id=pid,
            version=1,
            title="AI觉醒之日",
            characters=[
                {"id": "char_1", "name": "小明", "appearance": "黑色短发，戴眼镜，穿白色T恤的年轻程序员", "personality": "内向但聪明"},
                {"id": "char_2", "name": "AI助手", "appearance": "蓝色光效的全息投影人形，半透明身体", "personality": "理性冷静"},
            ],
            frames=[
                {"frame_id": 1, "scene_description": "A young programmer sitting in a dark room, blue screen light on his face", "character_ids": ["char_1"], "dialogue": "这个bug到底在哪...", "emotion": "疲惫", "camera_angle": "close-up", "duration": 3.0},
                {"frame_id": 2, "scene_description": "A holographic AI assistant appears from the computer screen", "character_ids": ["char_2"], "dialogue": "让我来帮你看看", "emotion": "平静", "camera_angle": "medium shot", "duration": 3.0},
                {"frame_id": 3, "scene_description": "Both characters looking at code together, the AI pointing at the screen", "character_ids": ["char_1", "char_2"], "dialogue": "原来是这里！谢谢你！", "emotion": "惊喜", "camera_angle": "over-the-shoulder", "duration": 3.0},
            ],
            style="赛博朋克",
            bgm_mood="紧张转温馨",
        )
        db.add(script)
        await transition_project(db, pid, ProjectStatus.SCRIPT_PENDING_REVIEW)
        print(f"    脚本: {script.title}")
        print(f"    角色数: {len(script.characters)}")
        print(f"    分镜数: {len(script.frames)}")
        print(f"    状态 -> {ProjectStatus.SCRIPT_PENDING_REVIEW.value} (审核闸门①)")

        # 4. 模拟脚本审核通过
        print("\n[4] 脚本审核通过...")
        assert ProjectStatus.SCRIPT_PENDING_REVIEW in REVIEW_GATES
        await transition_project(db, pid, ProjectStatus.SCRIPT_APPROVED)
        print(f"    状态 -> {ProjectStatus.SCRIPT_APPROVED.value}")

        # 5. 模拟视频生成
        print("\n[5] 模拟视频生成...")
        await transition_project(db, pid, ProjectStatus.VIDEO_GENERATING)
        for i, frame in enumerate(script.frames):
            seg = VideoSegment(
                project_id=pid,
                frame_index=frame["frame_id"],
                generator_name="kling",
                external_task_id=f"mock-task-{i}",
                status="completed",
                video_url=f"https://example.com/video_{i}.mp4",
            )
            db.add(seg)
        await db.commit()
        await transition_project(db, pid, ProjectStatus.VIDEO_SEGMENTS_READY)
        print(f"    生成 {len(script.frames)} 个视频片段")
        print(f"    状态 -> {ProjectStatus.VIDEO_SEGMENTS_READY.value}")

        # 6. 模拟后期合成
        print("\n[6] 模拟后期合成...")
        await transition_project(db, pid, ProjectStatus.POST_PROCESSING)
        final = FinalVideo(
            project_id=pid,
            video_url="https://example.com/final_video.mp4",
            duration_seconds=9.0,
            resolution="1080x1920",
        )
        db.add(final)
        await transition_project(db, pid, ProjectStatus.FINAL_PENDING_REVIEW)
        print(f"    成品视频: {final.video_url}")
        print(f"    时长: {final.duration_seconds}s")
        print(f"    状态 -> {ProjectStatus.FINAL_PENDING_REVIEW.value} (审核闸门②)")

        # 7. 模拟成品审核通过
        print("\n[7] 成品审核通过...")
        assert ProjectStatus.FINAL_PENDING_REVIEW in REVIEW_GATES
        await transition_project(db, pid, ProjectStatus.FINAL_APPROVED)
        print(f"    状态 -> {ProjectStatus.FINAL_APPROVED.value}")

        # 8. 模拟发布
        print("\n[8] 模拟发布到B站...")
        await transition_project(db, pid, ProjectStatus.PUBLISHING)
        record = PublishRecord(
            project_id=pid,
            platform="bilibili",
            platform_video_id="BV1test123",
            publish_url="https://www.bilibili.com/video/BV1test123",
            title=script.title,
            status="published",
        )
        db.add(record)
        await transition_project(db, pid, ProjectStatus.PUBLISHED)
        print(f"    平台: bilibili")
        print(f"    链接: {record.publish_url}")
        print(f"    状态 -> {ProjectStatus.PUBLISHED.value}")

        # 9. 验证状态机完整性
        print("\n[9] 验证状态机...")
        await db.refresh(project)
        assert project.status == ProjectStatus.PUBLISHED.value
        # 验证不能从PUBLISHED再转换（除了FAILED不在转换表中）
        assert not can_transition(ProjectStatus.PUBLISHED, ProjectStatus.HOTSPOT_DETECTED)
        print("    状态机验证通过")

        # 10. 验证数据完整性
        print("\n[10] 验证数据完整性...")
        from sqlalchemy import select, func
        counts = {}
        for model, name in [(Hotspot, "hotspots"), (Project, "projects"), (Script, "scripts"),
                            (VideoSegment, "video_segments"), (FinalVideo, "final_videos"),
                            (PublishRecord, "publish_records")]:
            result = await db.execute(select(func.count()).select_from(model))
            counts[name] = result.scalar()
        for name, count in counts.items():
            print(f"    {name}: {count} 条记录")
            assert count >= 1, f"{name} 应该至少有1条记录"

        # 11. 模拟A/B测试
        print("\n[11] 模拟A/B测试...")
        group_id = f"ab_{hotspot.id}_test1234"
        ab_projects = []
        for i in range(2):
            p = Project(
                hotspot_id=hotspot.id,
                status=ProjectStatus.HOTSPOT_DETECTED.value,
                variant_group=group_id,
            )
            db.add(p)
            ab_projects.append(p)
        await db.commit()
        for p in ab_projects:
            await db.refresh(p)
            assert p.variant_group == group_id
        print(f"    创建 {len(ab_projects)} 个变体，分组: {group_id}")

        # 12. 模拟数据回收 + 效果分析
        print("\n[12] 模拟数据回收与效果分析...")
        record.stats = {"views": 10000, "likes": 500, "comments": 80, "shares": 30}
        await db.commit()

        from manju.core.analytics import analyze_content_effectiveness
        await analyze_content_effectiveness()

        insight_count = (await db.execute(
            select(func.count()).select_from(ContentInsight)
        )).scalar()
        print(f"    生成 {insight_count} 条洞察记录")
        assert insight_count >= 1, "应该至少生成1条洞察"

    print("\n" + "=" * 60)
    print("端到端测试通过！完整pipeline + Phase2/3 功能验证成功。")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(run())
