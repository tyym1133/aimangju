import enum


class ProjectStatus(str, enum.Enum):
    HOTSPOT_DETECTED = "hotspot_detected"
    SCRIPT_GENERATING = "script_generating"
    SCRIPT_PENDING_REVIEW = "script_pending_review"
    SCRIPT_APPROVED = "script_approved"
    VIDEO_GENERATING = "video_generating"
    VIDEO_SEGMENTS_READY = "video_segments_ready"
    POST_PROCESSING = "post_processing"
    FINAL_PENDING_REVIEW = "final_pending_review"
    FINAL_APPROVED = "final_approved"
    PUBLISHING = "publishing"
    PUBLISHED = "published"
    FAILED = "failed"


# Valid state transitions
TRANSITIONS: dict[ProjectStatus, list[ProjectStatus]] = {
    ProjectStatus.HOTSPOT_DETECTED: [ProjectStatus.SCRIPT_GENERATING, ProjectStatus.FAILED],
    ProjectStatus.SCRIPT_GENERATING: [ProjectStatus.SCRIPT_PENDING_REVIEW, ProjectStatus.FAILED],
    ProjectStatus.SCRIPT_PENDING_REVIEW: [ProjectStatus.SCRIPT_APPROVED, ProjectStatus.FAILED],
    ProjectStatus.SCRIPT_APPROVED: [ProjectStatus.VIDEO_GENERATING, ProjectStatus.FAILED],
    ProjectStatus.VIDEO_GENERATING: [ProjectStatus.VIDEO_SEGMENTS_READY, ProjectStatus.FAILED],
    ProjectStatus.VIDEO_SEGMENTS_READY: [ProjectStatus.POST_PROCESSING, ProjectStatus.FAILED],
    ProjectStatus.POST_PROCESSING: [ProjectStatus.FINAL_PENDING_REVIEW, ProjectStatus.FAILED],
    ProjectStatus.FINAL_PENDING_REVIEW: [ProjectStatus.FINAL_APPROVED, ProjectStatus.FAILED],
    ProjectStatus.FINAL_APPROVED: [ProjectStatus.PUBLISHING, ProjectStatus.FAILED],
    ProjectStatus.PUBLISHING: [ProjectStatus.PUBLISHED, ProjectStatus.FAILED],
}

# States that pause for human review
REVIEW_GATES = {ProjectStatus.SCRIPT_PENDING_REVIEW, ProjectStatus.FINAL_PENDING_REVIEW}


def can_transition(current: ProjectStatus, target: ProjectStatus) -> bool:
    return target in TRANSITIONS.get(current, [])
