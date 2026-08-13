"""Strict model identifier policy.

Model identifiers are passed as a single subprocess argument; they are never
interpolated into a shell command.
"""

import re
from typing import Collection, Optional

from errors import ValidationError

DEFAULT_MODEL_TAG = "muse-glimmer:30b-q4_K_M"
APPROVED_MODEL_TAGS = frozenset((DEFAULT_MODEL_TAG,))
_MODEL_TAG = re.compile(
    r"\A[a-z0-9](?:[a-z0-9._-]{0,62})(?:/[a-z0-9][a-z0-9._-]{0,62})?"
    r"(?::[A-Za-z0-9][A-Za-z0-9._-]{0,63})?\Z"
)


def validate_model_tag(
    tag: str,
    approved_tags: Optional[Collection[str]] = None,
) -> str:
    if not isinstance(tag, str) or not tag or len(tag) > 128:
        raise ValidationError("モデル名は1〜128文字で指定してください。")
    if not _MODEL_TAG.fullmatch(tag):
        raise ValidationError("モデル名に使用できない文字または形式が含まれています。")
    allowed = APPROVED_MODEL_TAGS if approved_tags is None else frozenset(approved_tags)
    if tag not in allowed:
        raise ValidationError("承認済みモデル一覧にないモデルは使用できません。")
    return tag
