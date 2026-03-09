from manju.postprocess.tts import assign_voices


def test_assign_voices():
    characters = [
        {"id": "char_1", "name": "Alice"},
        {"id": "char_2", "name": "Bob"},
    ]
    mapping = assign_voices(characters)
    assert "char_1" in mapping
    assert "char_2" in mapping
    assert mapping["char_1"] != mapping["char_2"]
