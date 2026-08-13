"""Privacy-aware application logging and bounded retention."""

import logging
import logging.handlers
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, List, Optional, Sequence

from paths import ensure_within_root


_QUOTED_SECRET = re.compile(
    r"(?i)([\"']?(?:password|passwd|api[_-]?key|access[_-]?token|token|prompt|document_body)"
    r"[\"']?\s*[:=]\s*)([\"'])(.*?)(\2)"
)
_PLAIN_SECRET = re.compile(
    r"(?i)(\b(?:password|passwd|api[_-]?key|access[_-]?token|token)\s*[:=]\s*)"
    r"([^\s,;&\"']+)"
)
_BEARER_SECRET = re.compile(r"(?i)(Authorization\s*:\s*Bearer\s+)([^\s,;]+)")
_PRIVATE_LINE = re.compile(r"(?i)(\b(?:prompt|document_body)\s*[:=]\s*)([^\r\n]+)")


def redact_text(text: str, sensitive_values: Optional[Sequence[str]] = None) -> str:
    """Redact recognized credentials and caller-supplied sensitive values."""

    cleaned = str(text)
    cleaned = _QUOTED_SECRET.sub(
        lambda match: match.group(1) + match.group(2) + "[REDACTED]" + match.group(4),
        cleaned,
    )
    cleaned = _PRIVATE_LINE.sub(lambda match: match.group(1) + "[REDACTED]", cleaned)
    cleaned = _BEARER_SECRET.sub(lambda match: match.group(1) + "[REDACTED]", cleaned)
    cleaned = _PLAIN_SECRET.sub(lambda match: match.group(1) + "[REDACTED]", cleaned)
    for value in sorted((sensitive_values or ()), key=len, reverse=True):
        if value:
            cleaned = cleaned.replace(value, "[REDACTED]")
    return cleaned


class RedactingFilter(logging.Filter):
    def __init__(self, sensitive_values: Optional[Sequence[str]] = None) -> None:
        super().__init__()
        self.sensitive_values = tuple(sensitive_values or ())

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = redact_text(record.getMessage(), self.sensitive_values)
        record.args = ()
        return True


def configure_logging(
    log_dir: Path,
    *,
    retention_days: int = 30,
    sensitive_values: Optional[Sequence[str]] = None,
) -> logging.Logger:
    """Create daily rotating logs without recording prompts or documents."""

    if retention_days < 1 or retention_days > 3650:
        raise ValueError("ログ保持日数は1〜3650日で指定してください。")
    log_dir.mkdir(parents=True, exist_ok=True)
    if log_dir.is_symlink():
        raise ValueError("ログフォルダにシンボリックリンクは使用できません。")

    logger = logging.getLogger("local_ai_tool")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    for existing in list(logger.handlers):
        existing.close()
        logger.removeHandler(existing)

    handler = logging.handlers.TimedRotatingFileHandler(
        str(log_dir / "app.log"),
        when="midnight",
        backupCount=retention_days,
        encoding="utf-8",
        utc=True,
    )
    handler.setFormatter(
        logging.Formatter("%(asctime)sZ %(levelname)s correlation=%(correlation_id)s %(message)s")
    )
    handler.addFilter(RedactingFilter(sensitive_values))
    logger.addHandler(handler)
    return logger


def cleanup_old_logs(
    log_dir: Path,
    *,
    now: Optional[datetime] = None,
    retention_days: int = 30,
    active_names: Sequence[str] = ("app.log", "error.log", "fix_history.log"),
) -> List[Path]:
    """Delete old rotated logs without following links or leaving ``log_dir``."""

    if retention_days < 1:
        raise ValueError("保持日数は1日以上で指定してください。")
    root = Path(os.path.abspath(str(log_dir)))
    if not root.exists() or not root.is_dir() or root.is_symlink():
        return []
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    cutoff = current.timestamp() - retention_days * 86400
    allowed_prefixes = tuple(name + "." for name in active_names)
    deleted = []
    for child in root.iterdir():
        if child.name in active_names or not child.name.startswith(allowed_prefixes):
            continue
        if child.is_symlink() or not child.is_file():
            continue
        confined = ensure_within_root(root, child)
        if confined.stat().st_mtime < cutoff:
            confined.unlink()
            deleted.append(child)
    return sorted(deleted)
