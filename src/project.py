"""Centralized project layout; description is read-only, creation is explicit."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Tuple


DIRECTORY_NAMES = ("src", "docs", "logs", "tests", "script", "data", "proposed_patches")


@dataclass(frozen=True)
class ProjectLayout:
    root: Path

    def __init__(self, root: Path) -> None:
        object.__setattr__(self, "root", Path(os.path.abspath(str(root))))

    @property
    def directories(self) -> Dict[str, Path]:
        return {name: self.root / name for name in DIRECTORY_NAMES}

    def initialize(self) -> Tuple[Path, ...]:
        created = []
        self.root.mkdir(parents=True, exist_ok=True)
        if self.root.is_symlink():
            raise ValueError("プロジェクトルートにシンボリックリンクは使用できません。")
        for path in self.directories.values():
            if not path.exists():
                path.mkdir()
                created.append(path)
            elif not path.is_dir() or path.is_symlink():
                raise ValueError("必要なフォルダ名が安全なフォルダではありません: {}".format(path.name))
        return tuple(created)
