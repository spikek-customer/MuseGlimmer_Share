"""Minimal loopback-only client for the documented Ollama JSON API."""

import json
import urllib.request
from typing import Callable, Dict, Mapping, Optional, Tuple
from urllib.parse import urlparse

from model_policy import DEFAULT_MODEL_TAG, validate_model_tag


class OllamaClient:
    def __init__(
        self,
        base_url: str = "http://127.0.0.1:11434",
        *,
        opener: Callable = urllib.request.urlopen,
        timeout: float = 30.0,
    ) -> None:
        parsed = urlparse(base_url)
        if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "::1", "localhost"}:
            raise ValueError("Ollama接続先はローカルループバックだけを許可します。")
        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("Ollama接続先URLに認証情報やクエリは指定できません。")
        self.base_url = base_url.rstrip("/")
        self.opener = opener
        self.timeout = timeout

    def _request(self, path: str, payload: Optional[Mapping[str, object]] = None) -> Dict[str, object]:
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            self.base_url + path,
            data=data,
            headers={"Content-Type": "application/json"},
            method="GET" if data is None else "POST",
        )
        with self.opener(request, timeout=self.timeout) as response:
            if not 200 <= int(response.status) < 300:
                raise RuntimeError("Ollama APIがHTTP {}を返しました。".format(response.status))
            parsed = json.loads(response.read().decode("utf-8"))
        if not isinstance(parsed, dict):
            raise ValueError("Ollama API応答の形式が不正です。")
        return parsed

    def list_models(self) -> Tuple[str, ...]:
        response = self._request("/api/tags")
        models = response.get("models", [])
        if not isinstance(models, list):
            raise ValueError("Ollamaモデル一覧の形式が不正です。")
        return tuple(
            str(item["name"])
            for item in models
            if isinstance(item, dict) and isinstance(item.get("name"), str)
        )

    def pull(self, tag: str = DEFAULT_MODEL_TAG) -> Dict[str, object]:
        approved = validate_model_tag(tag)
        return self._request("/api/pull", {"name": approved, "stream": False})

    def generate_healthcheck(self, tag: str = DEFAULT_MODEL_TAG) -> Dict[str, object]:
        approved = validate_model_tag(tag)
        return self._request(
            "/api/generate",
            {"model": approved, "prompt": "日本語で OK とだけ回答してください。", "stream": False},
        )

    def unload(self, tag: str = DEFAULT_MODEL_TAG) -> Dict[str, object]:
        approved = validate_model_tag(tag)
        return self._request(
            "/api/generate",
            {"model": approved, "prompt": "", "stream": False, "keep_alive": 0},
        )
