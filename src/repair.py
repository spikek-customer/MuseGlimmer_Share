"""Approval-gated text patch proposals with integrity checks and backups."""

import difflib
import json
import os
import shutil
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Optional, Union

from errors import ApprovalError, IntegrityError, ValidationError
from io_utils import atomic_write_json, atomic_write_text, sha256_file, sha256_text
from paths import ensure_within_root, safe_relative_path


@dataclass(frozen=True)
class PatchResult:
    proposal_id: str
    target_path: Path
    backup_path: Path


@dataclass(frozen=True)
class Proposal:
    path: Path
    approval_token: str
    sha256: str

    def exists(self) -> bool:
        return self.path.exists()

    def read_text(self, encoding: str = "utf-8") -> str:
        return self.path.read_text(encoding=encoding)


class PatchManager:
    def __init__(self, root: Path, patch_dir: Path, history_path: Path) -> None:
        self.root = Path(os.path.abspath(str(root)))
        self.root.mkdir(parents=True, exist_ok=True)
        self.patch_dir = ensure_within_root(self.root, patch_dir, allow_missing=True)
        self.history_path = ensure_within_root(self.root, history_path, allow_missing=True)
        self.patch_dir.mkdir(parents=True, exist_ok=True)
        self.history_path.parent.mkdir(parents=True, exist_ok=True)

    def create_proposal(
        self,
        target_path: Path,
        new_content: str,
        observed_facts: Iterable[str] = (),
        cause_candidates: Iterable[str] = (),
        rationale_summary: str = "",
    ) -> Proposal:
        target = ensure_within_root(self.root, self.root / target_path)
        if not target.is_file() or target.is_symlink():
            raise ValidationError("パッチ対象は管理領域内の通常ファイルに限られます。")
        old_content = target.read_text(encoding="utf-8")
        proposal_id = uuid.uuid4().hex
        relative = safe_relative_path(self.root, target)
        diff = "".join(
            difflib.unified_diff(
                old_content.splitlines(True),
                new_content.splitlines(True),
                fromfile=relative,
                tofile=relative,
            )
        )
        payload = {
            "schema_version": 1,
            "proposal_id": proposal_id,
            "target_relative_path": relative,
            "expected_sha256": sha256_file(target),
            "replacement_sha256": sha256_text(new_content),
            "replacement_text": new_content,
            "diff": diff,
            "observed_facts": [str(item) for item in observed_facts],
            "cause_candidates": [str(item) for item in cause_candidates],
            "rationale_summary": str(rationale_summary),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "approval_note": "承認文字列は提案IDと提案ファイルのSHA-256を含みます。",
        }
        proposal_path = self.patch_dir / (proposal_id + ".json")
        atomic_write_json(proposal_path, payload)
        proposal_sha256 = sha256_file(proposal_path)
        self._append_history({"event": "proposal_created", **self._history_view(payload)})
        return Proposal(
            path=proposal_path,
            approval_token="APPLY {} {}".format(proposal_id, proposal_sha256),
            sha256=proposal_sha256,
        )

    def apply(self, proposal_path: Union[Proposal, Path], approval_token: str) -> PatchResult:
        proposal_reference: Optional[Proposal] = (
            proposal_path if isinstance(proposal_path, Proposal) else None
        )
        raw_path = proposal_reference.path if proposal_reference else proposal_path
        proposal = ensure_within_root(self.patch_dir, raw_path)
        if proposal_reference and sha256_file(proposal) != proposal_reference.sha256:
            raise IntegrityError("確認後にパッチ提案が変更されたため適用を中止しました。")
        try:
            data = json.loads(proposal.read_text(encoding="utf-8"))
        except (OSError, ValueError, TypeError) as exc:
            raise IntegrityError("パッチ提案を読み取れません。") from exc
        if data.get("schema_version") != 1:
            raise IntegrityError("パッチ提案の形式が未対応です。")
        expected_token = "APPLY {} {}".format(
            str(data.get("proposal_id", "")), sha256_file(proposal)
        )
        if proposal_reference and approval_token != proposal_reference.approval_token:
            raise ApprovalError("表示された承認文字列と完全一致しないため変更しません。")
        if approval_token != expected_token:
            self._append_history(
                {"event": "proposal_not_applied", "proposal_id": data.get("proposal_id"), "reason": "approval_missing"}
            )
            raise ApprovalError("表示された承認文字列と完全一致しないため変更しません。")
        target = ensure_within_root(
            self.root,
            self.root / str(data["target_relative_path"]),
        )
        if sha256_file(target) != data.get("expected_sha256"):
            raise IntegrityError("確認後に対象ファイルが変更されたため適用を中止しました。")
        replacement = str(data.get("replacement_text", ""))
        if sha256_text(replacement) != data.get("replacement_sha256"):
            raise IntegrityError("パッチ内容のハッシュが一致しません。")

        backup_dir = self.patch_dir / "backups"
        backup_dir.mkdir(parents=True, exist_ok=True)
        backup = backup_dir / (str(data["proposal_id"]) + ".bak")
        shutil.copy2(str(target), str(backup), follow_symlinks=False)
        atomic_write_text(target, replacement)
        self._append_history(
            {"event": "proposal_applied", **self._history_view(data), "backup_relative_path": safe_relative_path(self.root, backup)}
        )
        return PatchResult(str(data["proposal_id"]), target, backup)

    def rollback(self, result: PatchResult, approval_token: str) -> None:
        expected = "ROLLBACK " + result.proposal_id
        if approval_token != expected:
            raise ApprovalError("ロールバック承認文字列が一致しません。")
        backup = ensure_within_root(self.root, result.backup_path)
        target = ensure_within_root(self.root, result.target_path)
        shutil.copy2(str(backup), str(target), follow_symlinks=False)
        self._append_history({"event": "proposal_rolled_back", "proposal_id": result.proposal_id})

    def _history_view(self, data):
        return {
            "proposal_id": data.get("proposal_id"),
            "target_relative_path": data.get("target_relative_path"),
            "expected_sha256": data.get("expected_sha256"),
            "replacement_sha256": data.get("replacement_sha256"),
            "observed_facts": data.get("observed_facts", []),
            "cause_candidates": data.get("cause_candidates", []),
            "rationale_summary": data.get("rationale_summary", ""),
            "recorded_at": datetime.now(timezone.utc).isoformat(),
        }

    def _append_history(self, event) -> None:
        self.history_path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n"
        with self.history_path.open("a", encoding="utf-8") as handle:
            handle.write(line)
            handle.flush()
            os.fsync(handle.fileno())
