"""Ownership-ledger uninstall preview and exact-approval execution."""

import hashlib
import json
from dataclasses import dataclass
from typing import Tuple

from errors import ApprovalError
from manifest import OwnershipManifest, ResourceKind


@dataclass(frozen=True)
class UninstallPlan:
    plan_id: str
    deletable: Tuple[str, ...]
    retained: Tuple[str, ...]
    changed: Tuple[str, ...]
    approval_token: str


@dataclass(frozen=True)
class UninstallReport:
    deleted: Tuple[str, ...]
    retained: Tuple[str, ...]
    failed: Tuple[str, ...]


class Uninstaller:
    def __init__(self, manifest: OwnershipManifest) -> None:
        self.manifest = manifest

    def plan(self) -> UninstallPlan:
        deletable = []
        retained = []
        changed = []
        for record in self.manifest.resources:
            if record.shared or record.kind != ResourceKind.FILE:
                retained.append(record.relative_path)
            elif self.manifest.verify_record(record):
                deletable.append(record.relative_path)
            else:
                changed.append(record.relative_path)
        serial = json.dumps(
            {"delete": sorted(deletable), "retain": sorted(retained), "changed": sorted(changed)},
            sort_keys=True,
            separators=(",", ":"),
        )
        plan_id = hashlib.sha256(serial.encode("utf-8")).hexdigest()[:16]
        return UninstallPlan(
            plan_id,
            tuple(sorted(deletable)),
            tuple(sorted(retained)),
            tuple(sorted(changed)),
            "UNINSTALL " + plan_id,
        )

    def apply(self, plan: UninstallPlan, approval_token: str) -> UninstallReport:
        if approval_token != plan.approval_token:
            raise ApprovalError("アンインストール計画の承認文字列が一致しません。")
        current = self.plan()
        if current.plan_id != plan.plan_id:
            raise PermissionError("確認後に所有資源の状態が変わったため削除しません。")
        deleted = []
        failed = []
        for relative in plan.deletable:
            try:
                self.manifest.delete_owned(relative)
                deleted.append(relative)
            except (OSError, PermissionError, ValueError):
                failed.append(relative)
        return UninstallReport(tuple(deleted), plan.retained + plan.changed, tuple(failed))
