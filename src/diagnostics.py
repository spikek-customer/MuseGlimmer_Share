"""Privacy-minimized diagnostics with facts and hypotheses kept separate."""

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import List

from io_utils import atomic_write_json
from logging_config import redact_text


@dataclass(frozen=True)
class ObservedFact:
    category: str
    message: str


@dataclass(frozen=True)
class CauseCandidate:
    cause: str
    evidence_summary: str
    confidence: str


@dataclass
class DiagnosticReport:
    correlation_id: str
    facts: List[ObservedFact] = field(default_factory=list)
    candidates: List[CauseCandidate] = field(default_factory=list)

    def add_fact(self, category: str, message: str) -> None:
        self.facts.append(ObservedFact(redact_text(category), redact_text(message)))

    def add_candidate(self, cause: str, evidence_summary: str, confidence: str) -> None:
        if confidence not in {"low", "medium", "high"}:
            raise ValueError("確信度は low / medium / high で指定してください。")
        self.candidates.append(
            CauseCandidate(
                redact_text(cause), redact_text(evidence_summary), confidence
            )
        )

    def write_json(self, path: Path) -> Path:
        return atomic_write_json(
            Path(path),
            {
                "schema_version": 1,
                "correlation_id": redact_text(self.correlation_id),
                "created_at": datetime.now(timezone.utc).isoformat(),
                "facts": [asdict(item) for item in self.facts],
                "candidates": [asdict(item) for item in self.candidates],
                "privacy_note": "プロンプト、文書本文、認証情報は保存しません。",
            },
        )
