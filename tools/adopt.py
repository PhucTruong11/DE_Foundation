"""Preview, check or add the portable DE Foundation pack to an existing project."""

import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
ENTRIES = {
    "agents": "AGENTS.md",
    "claude": "CLAUDE.md",
    "gemini": "GEMINI.md",
    "copilot": ".github/copilot-instructions.md",
    "cursor": ".cursor/rules/de-foundation.mdc",
}
# Only reviewed material travels. Private notes and the source library stay here.
FILES = {
    "rules": "core.md code.md pipeline.md case-study.md",
    "playbooks": "ai-dlc.md business.md git-github.md non-functional.md review.md performance.md",
    "domains": "README.md product.md market.md defi.md",
    "templates": "spec.md goal-plan.md case-study.md benchmark.md dev-review.md handoff.md",
    "tools": "README.md reconcile.py",
    "examples/retail": "README.md aggregate.py events.csv expected.csv correct.csv wrong.csv evidence.md",
    "tests": "test_reconcile.py test_retail.py",
    ".github": "pull_request_template.md",
}
SKILLS = ("git", "plan", "code", "context", "pipeline", "performance",
          "discovery", "case-study", "evidence-review")
MARKER = "<!-- de-foundation -->"
INSTRUCTION = f"""{MARKER}
## DE Foundation

Đọc `.de-foundation/rules/core.md` từ gốc dự án và chọn skill liên quan trước khi làm.
Giữ chỉ dẫn riêng của dự án và quyền đã được giao. Phản hồi bằng tiếng Việt.
Khi bàn giao, ghi phiên bản, kiểm tra thực tế và phần chưa chạy.
<!-- /de-foundation -->
"""


def package():
    names = [Path(folder) / name for folder, files in FILES.items() for name in files.split()]
    names.extend(Path(f"skills/de-{skill}/SKILL.md") for skill in SKILLS)
    for name in names:
        source = ROOT / name
        if source.resolve() != source:
            raise ValueError(f"Linked source: {name}")
        yield Path(".de-foundation") / name, source.read_bytes()


def existing(root, name):
    path = root / name
    for parent in name.parents:
        folder = root / parent
        if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
            raise ValueError(f"Blocked parent folder: {parent}")
    if path.is_symlink() or path.resolve() != path:
        raise ValueError(f"Linked destination: {name}")
    if not path.exists():
        return None
    if not path.is_file() or path.stat().st_nlink > 1:
        raise ValueError(f"Not a standalone file: {name}")
    return path.read_bytes()


def plan(root, agents):
    for name, content in package():
        old = existing(root, name)
        if old is None:
            yield name, "xb", content
        elif old.replace(b"\r\n", b"\n") != content.replace(b"\r\n", b"\n"):
            raise ValueError(f"Different local file, merge manually: {name}")

    for agent in dict.fromkeys(agents):
        name = Path(ENTRIES[agent])
        old = existing(root, name)
        header = "---\nalwaysApply: true\n---\n" if agent == "cursor" else ""
        block = header + INSTRUCTION
        if old is None:
            yield name, "xb", block.encode()
            continue
        text = old.decode("utf-8-sig").replace("\r\n", "\n")
        if text.count(MARKER) == 1 and block.strip() in text:
            continue
        if agent == "cursor" or MARKER in text or "\x00" in text:
            raise ValueError(f"Conflicting instructions: {name}")
        yield name, "ab", ("\n\n" + block).encode()


def warn_ignored(root, agents):
    """A local installation may work while a fresh clone loses its fixtures."""
    if not (root / ".git").exists():
        return
    names = [name.as_posix() for name, _ in package()]
    names.extend(ENTRIES[agent] for agent in agents)
    try:
        result = subprocess.run(
            ["git", "check-ignore", "--", *names], cwd=root, capture_output=True,
        )
    except FileNotFoundError:
        print("WARN: Git unavailable, ignore rules not checked", file=sys.stderr)
        return
    if result.returncode not in (0, 1):
        print("WARN: cannot check Git ignore rules", file=sys.stderr)
    for path in result.stdout.decode("utf-8", errors="replace").splitlines():
        print(f"WARN: ignored by Git: {path}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("--agent", choices=ENTRIES, action="append")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    root = args.target.resolve()
    if not root.is_dir() or (root.is_relative_to(ROOT) and not root.is_relative_to(ROOT / "tmp")):
        parser.error("Use an existing project outside Foundation, or a test folder under tmp")
    agents = args.agent or ENTRIES
    changes = list(plan(root, agents))
    warn_ignored(root, agents)
    for name, operation, content in changes:
        print("ADD" if operation == "xb" else "APPEND", name)
        if args.apply:
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open(operation) as stream:
                stream.write(content)
    print("Applied" if args.apply else "Pending", len(changes))
    return int(args.check and bool(changes))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(2)
