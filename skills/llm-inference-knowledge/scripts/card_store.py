#!/usr/bin/env python3
"""Small, dependency-free store for LLM inference knowledge cards."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any


PACKAGE_CARD_ROOT = Path(__file__).resolve().parent.parent / "cards"
DEFAULT_CARD_ROOT = Path(r"D:\昇腾计算\01新手材料\knowledge")
ROOT_ENVIRONMENT_VARIABLE = "LLM_INFERENCE_KNOWLEDGE_ROOT"
FRONTMATTER_RE = re.compile(r"\A---\r?\n(?P<meta>.*?)\r?\n---\r?\n(?P<body>.*)\Z", re.DOTALL)


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def slugify(value: str) -> str:
    normalized = value.casefold().strip()
    ascii_part = re.sub(r"[^a-z0-9]+", "-", normalized).strip("-")
    digest = hashlib.sha1(value.encode("utf-8")).hexdigest()[:8]
    return f"{ascii_part[:48] or 'llm-inference-card'}-{digest}"


def json_value(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def body_value(value: Any) -> str:
    if value is None or value == "":
        return "未提供"
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, indent=2)
    return str(value)


def parse_scalar(value: str) -> Any:
    value = value.strip()
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return value


def parse_card(path: Path) -> dict[str, Any]:
    raw = path.read_text(encoding="utf-8")
    match = FRONTMATTER_RE.match(raw)
    if not match:
        return {"id": path.stem, "body": raw, "path": str(path)}
    metadata: dict[str, Any] = {}
    for line in match.group("meta").splitlines():
        if not line.strip() or ":" not in line:
            continue
        key, value = line.split(":", 1)
        metadata[key.strip()] = parse_scalar(value)
    metadata["body"] = match.group("body").strip()
    metadata["path"] = str(path)
    return metadata


def render_card(card: dict[str, Any]) -> str:
    fields = [
        "id",
        "title",
        "topic",
        "tags",
        "created_at",
        "updated_at",
        "revision",
        "confidence",
        "source_type",
        "source_locator",
        "status",
        "supersedes",
    ]
    metadata = "\n".join(
        f"{field}: {json_value(card.get(field, [] if field in {'tags', 'supersedes'} else ''))}"
        for field in fields
    )
    body = card["body"].strip() + "\n"
    return f"---\n{metadata}\n---\n\n{body}"


def ensure_root(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    return root


def card_paths(root: Path) -> list[Path]:
    return sorted(path for path in root.glob("*.md") if path.is_file())


def resolve_root(explicit_root: str | None) -> Path:
    if explicit_root:
        return Path(explicit_root)
    configured_root = os.environ.get(ROOT_ENVIRONMENT_VARIABLE)
    if configured_root:
        return Path(configured_root)
    if os.name == "nt" and Path("D:\\").exists():
        return DEFAULT_CARD_ROOT
    return PACKAGE_CARD_ROOT


def read_input(path: str) -> dict[str, Any]:
    if path == "-":
        return json.load(sys.stdin)
    return json.loads(Path(path).read_text(encoding="utf-8"))


def capture(args: argparse.Namespace) -> int:
    root = ensure_root(resolve_root(args.root))
    payload = read_input(args.input)
    question = str(payload.get("question", "")).strip()
    answer = str(payload.get("answer", "")).strip()
    if not question or not answer:
        raise SystemExit("capture input requires non-empty question and answer")

    title = str(payload.get("title") or question).strip()
    card_id = str(payload.get("id") or slugify(title))
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", card_id):
        raise SystemExit("id must contain lowercase letters, digits and hyphens")
    path = root / f"{card_id}.md"
    previous = parse_card(path) if path.exists() else None
    now = utc_now()
    revision = int(previous.get("revision", 0)) + 1 if previous else 1

    sections = [
        f"# {title}",
        "## 原始问题",
        question,
        "## 核心结论",
        answer,
        "## 适用条件",
        body_value(payload.get("conditions")),
        "## 验证依据",
        body_value(payload.get("evidence")),
        "## 限制与失败模式",
        body_value(payload.get("limits")),
        "## 可执行步骤",
        body_value(payload.get("steps")),
    ]
    if previous:
        sections.extend(["## 修订记录", f"- {now} 更新至 revision {revision}"])

    card = {
        "id": card_id,
        "title": title,
        "topic": str(payload.get("topic") or "llm-inference"),
        "tags": payload.get("tags") or [],
        "created_at": previous.get("created_at", now) if previous else now,
        "updated_at": now,
        "revision": revision,
        "confidence": str(payload.get("confidence") or "user-provided"),
        "source_type": str(payload.get("source_type") or "user-provided-answer"),
        "source_locator": str(payload.get("source_locator") or "conversation"),
        "status": str(payload.get("status") or "active"),
        "supersedes": payload.get("supersedes") or [],
        "body": "\n\n".join(sections),
    }
    path.write_text(render_card(card), encoding="utf-8", newline="\n")
    print(
        json.dumps(
            {"id": card_id, "revision": revision, "path": str(path), "updated": bool(previous)},
            ensure_ascii=False,
        )
    )
    return 0


def query_tokens(value: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9_]+|[\u4e00-\u9fff]{2,}", value.casefold())
    for block in re.findall(r"[\u4e00-\u9fff]+", value):
        tokens.extend(block[index : index + 2] for index in range(len(block) - 1))
    return list(dict.fromkeys(tokens))


def search(args: argparse.Namespace) -> int:
    root = resolve_root(args.root)
    query = args.query.casefold().strip()
    tokens = query_tokens(query)
    results: list[dict[str, Any]] = []
    for path in card_paths(root):
        card = parse_card(path)
        haystack = path.read_text(encoding="utf-8").casefold()
        score = 0
        if query and query in haystack:
            score += 20
        score += sum(2 for token in tokens if token in haystack)
        if score:
            results.append(
                {
                    "id": card.get("id", path.stem),
                    "title": card.get("title", path.stem),
                    "revision": card.get("revision", 1),
                    "confidence": card.get("confidence", ""),
                    "status": card.get("status", "active"),
                    "score": score,
                    "path": str(path),
                }
            )
    results.sort(key=lambda item: (-item["score"], item["title"]))
    print(json.dumps(results[: args.limit], ensure_ascii=False, indent=2))
    return 0


def show(args: argparse.Namespace) -> int:
    root = resolve_root(args.root)
    candidate = root / f"{args.id}.md"
    if not candidate.exists():
        raise SystemExit(f"card not found: {args.id}")
    print(candidate.read_text(encoding="utf-8"))
    return 0


def list_cards(args: argparse.Namespace) -> int:
    root = resolve_root(args.root)
    cards = []
    for path in card_paths(root):
        card = parse_card(path)
        cards.append(
            {
                "id": card.get("id", path.stem),
                "title": card.get("title", path.stem),
                "revision": card.get("revision", 1),
                "status": card.get("status", "active"),
                "path": str(path),
            }
        )
    print(json.dumps(cards, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    capture_parser = subparsers.add_parser("capture")
    capture_parser.add_argument("--input", required=True, help="JSON file path, or - for stdin")
    capture_parser.add_argument("--root")
    capture_parser.set_defaults(handler=capture)

    search_parser = subparsers.add_parser("search")
    search_parser.add_argument("--query", required=True)
    search_parser.add_argument("--limit", type=int, default=5)
    search_parser.add_argument("--root")
    search_parser.set_defaults(handler=search)

    show_parser = subparsers.add_parser("show")
    show_parser.add_argument("--id", required=True)
    show_parser.add_argument("--root")
    show_parser.set_defaults(handler=show)

    list_parser = subparsers.add_parser("list")
    list_parser.add_argument("--root")
    list_parser.set_defaults(handler=list_cards)
    return parser


if __name__ == "__main__":
    parsed = build_parser().parse_args()
    raise SystemExit(parsed.handler(parsed))

