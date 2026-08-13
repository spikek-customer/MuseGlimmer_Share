"""Japanese, read-only-by-default command-line interface."""

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import List, Optional

from __init__ import __version__
from model_policy import validate_model_tag
from network_policy import audit_offline_environment, offline_environment
from preflight import run_preflight
from rag_policy import assess_document


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="local-ai-tool",
        description="ローカルAI環境を安全に診断する管理ツール",
    )
    parser.add_argument("--version", action="version", version=__version__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    preflight = subparsers.add_parser("preflight", help="PC環境を読み取り専用で診断")
    preflight.add_argument("--root", type=Path, default=Path.cwd())

    subparsers.add_parser("offline-audit", help="安全なオフライン設定を検査")

    model = subparsers.add_parser("validate-model", help="モデル名が承認済みか検査")
    model.add_argument("tag")

    document = subparsers.add_parser("assess-document", help="RAG取込前の文書を検査")
    document.add_argument("path", type=Path)
    document.add_argument("--max-bytes", type=int, default=50 * 1024 * 1024)
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "preflight":
            payload = run_preflight(args.root).to_dict()
        elif args.command == "offline-audit":
            environment = offline_environment()
            findings = audit_offline_environment(environment)
            payload = {
                "safe": not findings,
                "settings": environment,
                "findings": [asdict(item) for item in findings],
            }
        elif args.command == "validate-model":
            payload = {"approved": True, "tag": validate_model_tag(args.tag)}
        elif args.command == "assess-document":
            assessment = assess_document(args.path, max_bytes=args.max_bytes)
            payload = asdict(assessment)
            payload["path"] = str(assessment.path)
            payload["warnings"] = list(assessment.warnings)
        else:
            raise ValueError("未対応の操作です。")
    except (OSError, RuntimeError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return 0
