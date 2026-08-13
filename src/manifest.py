"""Ownership manifest for safe updates and uninstall previews."""

import json
import os
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import List, Optional

from errors import ManifestError
from io_utils import atomic_write_json, sha256_file
from paths import ensure_within_root, safe_relative_path


SCHEMA_VERSION = 1


class ResourceKind(str, Enum):
    FILE = "file"
    DIRECTORY = "directory"
    MODEL = "model"
    PROCESS = "process"


@dataclass(frozen=True)
class ResourceRecord:
    relative_path: str
    kind: ResourceKind
    sha256: Optional[str]
    shared: bool
    created_at: str


class OwnershipManifest:
    def __init__(self, root: Path, path: Path) -> None:
        self.root = Path(os.path.abspath(str(root)))
        self.root.mkdir(parents=True, exist_ok=True)
        self.path = ensure_within_root(self.root, path, allow_missing=True)
        self.resources: List[ResourceRecord] = []

    def register(
        self,
        path: Path,
        kind: ResourceKind,
        *,
        shared: bool = False,
    ) -> ResourceRecord:
        confined = ensure_within_root(self.root, path, allow_missing=False)
        if kind == ResourceKind.FILE and not confined.is_file():
            raise ManifestError("ファイルとして登録する対象が通常ファイルではありません。")
        if kind == ResourceKind.DIRECTORY and not confined.is_dir():
            raise ManifestError("フォルダとして登録する対象がフォルダではありません。")
        digest = sha256_file(confined) if kind == ResourceKind.FILE else None
        record = ResourceRecord(
            relative_path=safe_relative_path(self.root, confined),
            kind=kind,
            sha256=digest,
            shared=shared,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        self.resources = [r for r in self.resources if r.relative_path != record.relative_path]
        self.resources.append(record)
        self.resources.sort(key=lambda item: item.relative_path)
        return record

    def verify_record(self, record: ResourceRecord) -> bool:
        path = ensure_within_root(self.root, self.root / record.relative_path, allow_missing=True)
        if not path.exists() or path.is_symlink():
            return False
        if record.kind == ResourceKind.FILE:
            return path.is_file() and record.sha256 == sha256_file(path)
        if record.kind == ResourceKind.DIRECTORY:
            return path.is_dir()
        return True

    def save(self) -> Path:
        payload = {
            "schema_version": SCHEMA_VERSION,
            "root": str(self.root),
            "resources": [
                {**asdict(record), "kind": record.kind.value} for record in self.resources
            ],
        }
        return atomic_write_json(self.path, payload)

    @classmethod
    def load(cls, root: Path, path: Path) -> "OwnershipManifest":
        instance = cls(root, path)
        try:
            data = json.loads(instance.path.read_text(encoding="utf-8"))
        except (OSError, ValueError, TypeError) as exc:
            raise ManifestError("所有台帳を読み取れません。") from exc
        if data.get("schema_version") != SCHEMA_VERSION:
            raise ManifestError("所有台帳の形式が未対応です。")
        resources = data.get("resources")
        if not isinstance(resources, list):
            raise ManifestError("所有台帳のresourcesが不正です。")
        parsed = []
        try:
            for item in resources:
                record = ResourceRecord(
                    relative_path=str(item["relative_path"]),
                    kind=ResourceKind(item["kind"]),
                    sha256=item.get("sha256"),
                    shared=bool(item.get("shared", False)),
                    created_at=str(item["created_at"]),
                )
                ensure_within_root(instance.root, instance.root / record.relative_path, allow_missing=True)
                parsed.append(record)
        except (KeyError, TypeError, ValueError) as exc:
            raise ManifestError("所有台帳の資源情報が不正です。") from exc
        instance.resources = parsed
        return instance

    # Compatibility helpers used by adversarial tests and future wrappers.
    def add_file(self, relative_path: str, *, shared: bool = False) -> ResourceRecord:
        return self.register(self.root / relative_path, ResourceKind.FILE, shared=shared)

    def delete_owned(self, relative_path: str) -> None:
        """Delete one unchanged owned file; never follow links or infer ownership."""

        candidate = ensure_within_root(self.root, self.root / relative_path)
        record = next(
            (item for item in self.resources if item.relative_path == safe_relative_path(self.root, candidate)),
            None,
        )
        if record is None or record.kind != ResourceKind.FILE or record.shared:
            raise PermissionError("所有台帳で専有ファイルと確認できないため削除しません。")
        if candidate.is_symlink() or not self.verify_record(record):
            raise PermissionError("登録後に対象が変更されたため削除しません。")
        candidate.unlink()
        self.resources = [item for item in self.resources if item != record]
