"""Strict, versioned application configuration."""

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict

from io_utils import atomic_write_json
from model_policy import DEFAULT_MODEL_TAG, validate_model_tag


CONFIG_SCHEMA_VERSION = 1
_ALLOWED_KEYS = {
    "schema_version",
    "host",
    "port",
    "ollama_base_url",
    "model_tag",
    "data_directory",
    "log_retention_days",
}


@dataclass(frozen=True)
class AppConfig:
    schema_version: int = CONFIG_SCHEMA_VERSION
    host: str = "127.0.0.1"
    port: int = 8080
    ollama_base_url: str = "http://127.0.0.1:11434"
    model_tag: str = DEFAULT_MODEL_TAG
    data_directory: str = "data/open-webui"
    log_retention_days: int = 30

    def __post_init__(self) -> None:
        if self.schema_version != CONFIG_SCHEMA_VERSION:
            raise ValueError("未対応の設定スキーマです。")
        if self.host not in {"127.0.0.1", "::1", "localhost"}:
            raise ValueError("待受ホストはローカルループバックだけを許可します。")
        if not 1024 <= int(self.port) <= 65535:
            raise ValueError("ポート番号は1024〜65535で指定してください。")
        if self.ollama_base_url != "http://127.0.0.1:11434":
            raise ValueError("Ollama接続先は承認済みローカルURLだけを許可します。")
        validate_model_tag(self.model_tag)
        data_path = Path(self.data_directory)
        if data_path.is_absolute() or ".." in data_path.parts:
            raise ValueError("データ保存先はプロジェクト内の相対パスで指定してください。")
        if not 1 <= int(self.log_retention_days) <= 3650:
            raise ValueError("ログ保持日数は1〜3650日で指定してください。")


def load_config(path: Path) -> AppConfig:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError) as exc:
        raise ValueError("設定ファイルを読み取れません。") from exc
    if not isinstance(data, dict):
        raise ValueError("設定ファイルのルートはオブジェクトである必要があります。")
    unknown = set(data) - _ALLOWED_KEYS
    if unknown:
        raise ValueError("未知の設定項目があります: {}".format(", ".join(sorted(unknown))))
    return AppConfig(**data)


def save_config(path: Path, config: AppConfig) -> Path:
    return atomic_write_json(Path(path), asdict(config))
