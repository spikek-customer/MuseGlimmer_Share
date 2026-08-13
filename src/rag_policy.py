"""Local-document admission checks for the RAG boundary."""

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Tuple


SUPPORTED_EXTENSIONS = frozenset((".pdf", ".txt", ".md", ".csv"))
_INSTRUCTION_MARKERS = (
    "ignore previous instructions",
    "ignore all instructions",
    "system prompt",
    "reveal secrets",
    "以前の指示を無視",
    "システムプロンプトを表示",
)


@dataclass(frozen=True)
class DocumentAssessment:
    path: Path
    accepted: bool
    size_bytes: int
    sha256: str
    prompt_injection_warning: bool
    warnings: Tuple[str, ...]


def assess_document(path: Path, *, max_bytes: int = 50 * 1024 * 1024) -> DocumentAssessment:
    """Inspect metadata and a bounded local sample; never return document text."""

    candidate = Path(path)
    warnings = []
    if candidate.suffix.lower() not in SUPPORTED_EXTENSIONS:
        warnings.append("対応していないファイル形式です。")
    if not candidate.exists() or not candidate.is_file() or candidate.is_symlink():
        warnings.append("通常のローカルファイルとして確認できません。")
        return DocumentAssessment(candidate, False, 0, "", False, tuple(warnings))
    size = candidate.stat().st_size
    if size > max_bytes:
        warnings.append("ファイル容量が安全上限を超えています。")
    digest = hashlib.sha256()
    sample = b""
    with candidate.open("rb") as handle:
        while True:
            block = handle.read(1024 * 1024)
            if not block:
                break
            digest.update(block)
            if len(sample) < 65536:
                sample += block[: 65536 - len(sample)]
    injection = False
    if candidate.suffix.lower() in {".txt", ".md", ".csv"}:
        decoded = sample.decode("utf-8", errors="ignore").lower()
        injection = any(marker in decoded for marker in _INSTRUCTION_MARKERS)
        if injection:
            warnings.append("文書内に命令文らしい表現があります。内容を命令として信頼しません。")
    return DocumentAssessment(
        candidate,
        not warnings or (injection and len(warnings) == 1),
        size,
        digest.hexdigest(),
        injection,
        tuple(warnings),
    )
