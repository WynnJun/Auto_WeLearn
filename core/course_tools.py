"""Helpers for inspecting individual WeLearn course items."""
import math
import re
from typing import Optional, Tuple


DEFAULT_COURSE_SECONDS = 600

_DURATION_FIELDS = (
    "required_seconds",
    "remaining_seconds",
    "duration_seconds",
    "timelitsec",
    "learn_time",
    "learning_time",
    "study_time",
    "studytime",
    "timelimit",
    "time_limit",
    "required_time",
    "duration",
    "period",
    "length",
)


def is_course_complete(course: dict) -> Optional[bool]:
    """Return completion state, or None when the response is ambiguous."""
    value = course.get("iscomplete")
    if value is None:
        value = course.get("is_complete")

    if isinstance(value, bool):
        return value

    if value is not None:
        text = str(value).strip().lower()
        if not text:
            return None
        if "未" in text or text in {"false", "no", "not", "0", "none"}:
            return False
        if (
            "完成" in text
            or text in {"true", "yes", "1", "completed", "complete"}
            or "completed" in text
        ):
            return True

    progress = course.get("progress")
    try:
        return float(str(progress).rstrip("%")) >= 100
    except (TypeError, ValueError):
        return None


def completion_label(course: dict) -> str:
    state = is_course_complete(course)
    if state is True:
        return "已完成"
    if state is False:
        return "未完成"
    return "状态未知"


def format_duration(seconds: int) -> str:
    seconds = max(0, int(seconds))
    hours, remainder = divmod(seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"{hours} 小时 {minutes} 分 {secs} 秒"
    if minutes:
        return f"{minutes} 分 {secs} 秒"
    return f"{secs} 秒"


def extract_course_duration(
    course: dict,
    default_seconds: int = DEFAULT_COURSE_SECONDS,
) -> Tuple[int, bool]:
    """Return (seconds, came_from_platform)."""
    for field in _DURATION_FIELDS:
        if field not in course:
            continue
        parsed = _parse_duration_value(course[field], field)
        if parsed is not None:
            return parsed, True
    return max(1, int(default_seconds)), False


def _parse_duration_value(value, field_name: str) -> Optional[int]:
    if value is None or isinstance(value, bool):
        return None

    if isinstance(value, (int, float)):
        seconds = float(value)
        if "minute" in field_name.lower() or field_name.lower().endswith("_min"):
            seconds *= 60
        elif "hour" in field_name.lower():
            seconds *= 3600
        elif seconds > 100000:
            seconds /= 1000
        return max(1, math.ceil(seconds))

    text = str(value).strip()
    if not text:
        return None

    iso_match = re.fullmatch(
        r"P(?:(?P<days>\d+)D)?T(?:(?P<hours>\d+)H)?"
        r"(?:(?P<minutes>\d+)M)?(?:(?P<seconds>\d+(?:\.\d+)?)S)?",
        text,
        flags=re.IGNORECASE,
    )
    if iso_match:
        parts = {
            key: float(value or 0)
            for key, value in iso_match.groupdict().items()
        }
        total = (
            parts["days"] * 86400
            + parts["hours"] * 3600
            + parts["minutes"] * 60
            + parts["seconds"]
        )
        return max(1, math.ceil(total))

    clock_match = re.fullmatch(r"(?:(\d+):)?(\d{1,2}):(\d{1,2})(?:\.\d+)?", text)
    if clock_match:
        hours = int(clock_match.group(1) or 0)
        minutes = int(clock_match.group(2))
        seconds = int(clock_match.group(3))
        return max(1, hours * 3600 + minutes * 60 + seconds)

    chinese_match = re.fullmatch(
        r"\s*(?:(\d+)\s*小时)?\s*(?:(\d+)\s*分(?:钟)?)?\s*(?:(\d+)\s*秒)?\s*",
        text,
    )
    if chinese_match and any(chinese_match.groups()):
        hours = int(chinese_match.group(1) or 0)
        minutes = int(chinese_match.group(2) or 0)
        seconds = int(chinese_match.group(3) or 0)
        return max(1, hours * 3600 + minutes * 60 + seconds)

    try:
        return _parse_duration_value(float(text), field_name)
    except ValueError:
        return None
