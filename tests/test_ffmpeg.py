from manju.utils.ffmpeg import extract_frame, extract_best_frame, get_video_duration, get_video_resolution

# 这些测试需要ffmpeg和实际视频文件，仅验证函数可导入
def test_ffmpeg_functions_importable():
    assert callable(extract_frame)
    assert callable(extract_best_frame)
    assert callable(get_video_duration)
    assert callable(get_video_resolution)
