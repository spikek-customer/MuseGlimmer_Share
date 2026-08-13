"""Offline-first Open WebUI environment policy."""

from dataclasses import dataclass
from typing import Dict, List, Mapping, Optional


OFFLINE_REQUIREMENTS = {
    "HOST": "127.0.0.1",
    "OFFLINE_MODE": "true",
    "HF_HUB_OFFLINE": "1",
    "RAG_EMBEDDING_MODEL_AUTO_UPDATE": "False",
    "RAG_RERANKING_MODEL_AUTO_UPDATE": "False",
    "WHISPER_MODEL_AUTO_UPDATE": "False",
    "ENABLE_OPENAI_API": "False",
    "ENABLE_WEB_SEARCH": "False",
    "ENABLE_RAG_WEB_SEARCH": "False",
    "ENABLE_EXTERNAL_TOOLS": "False",
    "ENABLE_OAUTH": "False",
    "ENABLE_SIGNUP": "True",
    "WEBUI_AUTH": "True",
    "OLLAMA_BASE_URL": "http://127.0.0.1:11434",
    "NO_PROXY": "127.0.0.1,localhost,::1",
}

_PROXY_KEYS = frozenset(
    ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy")
)


@dataclass(frozen=True)
class PolicyFinding:
    key: str
    expected: str
    actual: Optional[str]
    message: str


def offline_environment(base: Optional[Mapping[str, str]] = None) -> Dict[str, str]:
    """Return a copy with safe offline defaults force-applied."""

    result = {key: value for key, value in dict(base or {}).items() if key not in _PROXY_KEYS}
    result.update(OFFLINE_REQUIREMENTS)
    return result


def audit_offline_environment(environment: Mapping[str, str]) -> List[PolicyFinding]:
    findings = []
    for key, expected in OFFLINE_REQUIREMENTS.items():
        actual = environment.get(key)
        if actual != expected:
            findings.append(
                PolicyFinding(
                    key=key,
                    expected=expected,
                    actual=actual,
                    message="オフライン安全設定が不足または変更されています。",
                )
            )
    return findings
