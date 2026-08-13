"""Path confinement helpers used before writes and deletions."""

import os
from pathlib import Path
from typing import Union

from errors import UnsafePathError

PathLike = Union[str, os.PathLike]


def ensure_within_root(
    root: PathLike,
    candidate: PathLike,
    *,
    allow_missing: bool = False,
    reject_symlink: bool = True,
    allow_root: bool = False,
) -> Path:
    """Return an absolute confined path or raise :class:`UnsafePathError`.

    ``resolve()`` alone is unsafe for deletion code because it follows symbolic
    links. This function first performs lexical confinement, then rejects every
    existing symbolic-link component between root and the target.
    """

    root_path = Path(os.path.abspath(os.fspath(root)))
    candidate_path = Path(os.path.abspath(os.fspath(candidate)))

    try:
        common = Path(os.path.commonpath((str(root_path), str(candidate_path))))
    except ValueError as exc:
        raise UnsafePathError("パスのドライブまたはルートが一致しません。") from exc

    if common != root_path:
        raise UnsafePathError("許可された管理フォルダの外は操作できません。")
    if candidate_path == root_path and not allow_root:
        raise UnsafePathError("管理フォルダ全体を対象にする操作は許可されていません。")
    if not root_path.exists() or not root_path.is_dir():
        raise UnsafePathError("管理フォルダが存在しません。")

    if reject_symlink:
        current = root_path
        if current.is_symlink():
            raise UnsafePathError("管理フォルダにシンボリックリンクは使用できません。")
        relative = candidate_path.relative_to(root_path)
        for part in relative.parts:
            current = current / part
            if current.is_symlink():
                raise UnsafePathError("シンボリックリンクを経由する操作は拒否されました。")
            if not current.exists():
                break

    if not allow_missing and not candidate_path.exists():
        raise FileNotFoundError("対象が存在しません。")
    return candidate_path.resolve() if candidate_path.exists() else candidate_path


def safe_relative_path(root: PathLike, candidate: PathLike) -> str:
    """Return a portable relative path after confinement."""

    lexical_root = Path(os.path.abspath(os.fspath(root)))
    lexical_candidate = Path(os.path.abspath(os.fspath(candidate)))
    if lexical_candidate.exists():
        comparison_root = lexical_root.resolve()
        confined = lexical_candidate.resolve()
        try:
            common = Path(os.path.commonpath((str(comparison_root), str(confined))))
        except ValueError as exc:
            raise UnsafePathError("パスのドライブまたはルートが一致しません。") from exc
        if common != comparison_root or confined == comparison_root:
            raise UnsafePathError("許可された管理フォルダの外は操作できません。")
        return confined.relative_to(comparison_root).as_posix()
    confined = ensure_within_root(lexical_root, lexical_candidate, allow_missing=True)
    return confined.relative_to(lexical_root).as_posix()
