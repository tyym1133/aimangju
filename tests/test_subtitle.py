from manju.postprocess.subtitle import generate_ass_subtitle, _format_time


def test_format_time():
    assert _format_time(0) == "0:00:00.00"
    assert _format_time(65.5) == "0:01:05.50"
    assert _format_time(3661.25) == "1:01:01.25"


def test_generate_ass_subtitle(tmp_path):
    frames = [
        {"frame_id": 1, "dialogue": "你好世界", "duration": 3.0},
        {"frame_id": 2, "dialogue": "", "duration": 2.0},
        {"frame_id": 3, "dialogue": "再见", "duration": 3.0},
    ]
    output = str(tmp_path / "test.ass")
    result = generate_ass_subtitle(frames, output)
    with open(result) as f:
        content = f.read()
    assert "你好世界" in content
    assert "再见" in content
    assert content.count("Dialogue:") == 2  # empty dialogue skipped
