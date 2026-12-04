"""Typed error taxonomy (ERR-01 .. ERR-14) per Document 02 §14 & Document 06 §15."""

from __future__ import annotations


class PipelineError(Exception):
    """Structured stage-named pipeline error."""

    def __init__(
        self,
        stage: str,
        error_code: str,
        user_message: str,
        retryable: bool = True,
        next_action: str = "Try uploading a clear side-view MP4, MOV, or WebM clip.",
        cause: str | None = None,
        status_code: int = 400,
    ) -> None:
        super().__init__(user_message)
        self.stage = stage
        self.error_code = error_code
        self.user_message = user_message
        self.retryable = retryable
        self.next_action = next_action
        self.cause = cause
        self.status_code = status_code

    def to_dict(self) -> dict:
        return {
            "stage": self.stage,
            "error_code": self.error_code,
            "user_message": self.user_message,
            "retry_allowed": self.retryable,
            "next_action": self.next_action,
        }


ERROR_CATALOG = {
    "ERR-01": "This file type isn't supported. Use MP4, MOV, or WebM.",
    "ERR-02": "This video exceeds the size or duration limit.",
    "ERR-03": "We couldn't read or decode this video. Try re-exporting it as H.264 MP4.",
    "ERR-04": "Upload was interrupted. Please try again.",
    "ERR-05": "We couldn't find a person in enough frames. Make sure your full body is visible.",
    "ERR-06": "Part of the body is outside the frame or occluded; affected criteria will be marked cannot assess.",
    "ERR-07": "This recording does not appear to be a clear side view; measurements may carry higher uncertainty.",
    "ERR-08": "We didn't detect any squat repetitions in this video.",
    "ERR-09": "We couldn't reliably track the barbell; bar-dependent criteria are marked cannot assess.",
    "ERR-10": "Pose analysis is temporarily unavailable on this server.",
    "ERR-11": "AI explanation was unavailable or failed validation; template explanation shown instead.",
    "ERR-12": "Assessment skill validation failed.",
    "ERR-13": "Processing exceeded the time limit. Try a shorter clip.",
    "ERR-14": "Browser playback failed; try downloading or using the normalized MP4 copy.",
}
