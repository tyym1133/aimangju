from manju.core.state_machine import ProjectStatus, can_transition, REVIEW_GATES


def test_valid_transitions():
    assert can_transition(ProjectStatus.HOTSPOT_DETECTED, ProjectStatus.SCRIPT_GENERATING)
    assert can_transition(ProjectStatus.SCRIPT_GENERATING, ProjectStatus.SCRIPT_PENDING_REVIEW)
    assert can_transition(ProjectStatus.SCRIPT_PENDING_REVIEW, ProjectStatus.SCRIPT_APPROVED)
    assert can_transition(ProjectStatus.SCRIPT_APPROVED, ProjectStatus.VIDEO_GENERATING)
    assert can_transition(ProjectStatus.VIDEO_GENERATING, ProjectStatus.VIDEO_SEGMENTS_READY)
    assert can_transition(ProjectStatus.VIDEO_SEGMENTS_READY, ProjectStatus.POST_PROCESSING)
    assert can_transition(ProjectStatus.POST_PROCESSING, ProjectStatus.FINAL_PENDING_REVIEW)
    assert can_transition(ProjectStatus.FINAL_PENDING_REVIEW, ProjectStatus.FINAL_APPROVED)
    assert can_transition(ProjectStatus.FINAL_APPROVED, ProjectStatus.PUBLISHING)
    assert can_transition(ProjectStatus.PUBLISHING, ProjectStatus.PUBLISHED)


def test_invalid_transitions():
    assert not can_transition(ProjectStatus.HOTSPOT_DETECTED, ProjectStatus.PUBLISHED)
    assert not can_transition(ProjectStatus.SCRIPT_PENDING_REVIEW, ProjectStatus.VIDEO_GENERATING)
    assert not can_transition(ProjectStatus.PUBLISHED, ProjectStatus.HOTSPOT_DETECTED)


def test_any_state_can_fail():
    for status in ProjectStatus:
        if status in (ProjectStatus.PUBLISHED, ProjectStatus.FAILED):
            continue
        assert can_transition(status, ProjectStatus.FAILED)


def test_review_gates():
    assert ProjectStatus.SCRIPT_PENDING_REVIEW in REVIEW_GATES
    assert ProjectStatus.FINAL_PENDING_REVIEW in REVIEW_GATES
    assert len(REVIEW_GATES) == 2
