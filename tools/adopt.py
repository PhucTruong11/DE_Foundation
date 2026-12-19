"""Preview, check or link DE Foundation instructions, or install a portable copy."""

import argparse
import os
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile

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
    "examples/team": "tasks.md",
    "rules": "core.md code.md pipeline.md case-study.md",
    "playbooks": "ai-dlc.md business.md git-github.md non-functional.md review.md performance.md",
    "domains": "README.md product.md market.md defi.md cases.md",
    "templates": "spec.md goal-plan.md case-study.md benchmark.md dev-review.md handoff.md",
    "tools": "README.md reconcile.py contract.py benchmark.py route.py mutation.py replay.py dbt_evidence.py team.py",
    "examples/retail": "README.md aggregate.py events.csv expected.csv correct.csv wrong.csv evidence.md contract.json",
    "examples/contracts": "candles.json events.json",
    "tests": "test_reconcile.py test_retail.py test_contract.py test_benchmark.py test_replay.py test_dbt_evidence.py test_workflow.py test_team.py test_team_routing.py",
    ".github": "pull_request_template.md",
}
SKILLS = ("git", "plan", "code", "context", "pipeline", "performance",
          "discovery", "case-study", "evidence-review", "team")
MARKER = "<!-- de-foundation -->"
INSTRUCTION = f"""{MARKER}
## DE Foundation

Đọc `.de-foundation/rules/core.md` từ gốc dự án và chọn skill liên quan trước khi làm.
Giữ chỉ dẫn riêng của dự án và quyền đã được giao. Phản hồi bằng tiếng Việt.
Khi bàn giao, ghi phiên bản, kiểm tra thực tế và phần chưa chạy.
<!-- /de-foundation -->
"""


def package_paths():
    names = [Path(folder) / name for folder, files in FILES.items() for name in files.split()]
    names.extend(Path(f"skills/de-{skill}/SKILL.md") for skill in SKILLS)
    return names


def package():
    for name in package_paths():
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


def plan(root, agents, copy_pack):
    for name, content in package() if copy_pack else ():
        old = existing(root, name)
        if old is None:
            yield name, "xb", content
        elif old.replace(b"\r\n", b"\n") != content.replace(b"\r\n", b"\n"):
            raise ValueError(f"Different local file, merge manually: {name}")

    local = ".de-foundation/rules/core.md"
    shared = None
    if root.drive.lower() == ROOT.drive.lower():
        shared = Path(os.path.relpath(ROOT / "rules/core.md", root)).as_posix()
    reference, previous = (local, shared) if copy_pack else (shared, local)
    if not copy_pack and (not reference or not (root / reference).is_file()):
        raise ValueError("Missing shared rules/core.md. Use --mode copy for another drive.")
    for agent in dict.fromkeys(agents):
        name = Path(ENTRIES[agent])
        old = existing(root, name)
        header = "---\nalwaysApply: true\n---\n" if agent == "cursor" else ""
        block = header + INSTRUCTION.replace(local, reference)
        if old is None:
            yield name, "xb", block.encode()
            continue
        text = old.decode("utf-8-sig").replace("\r\n", "\n")
        if text.count(MARKER) == 1 and block.strip() in text:
            continue
        if (previous and text.count(MARKER) == 1
                and (header + INSTRUCTION.replace(local, previous)).strip() in text):
            # Chỉ thay đường dẫn trong khối chuẩn, giữ BOM và xuống dòng của dự án.
            start = old.index(MARKER.encode())
            yield name, "wb", old[:start] + old[start:].replace(previous.encode(), reference.encode(), 1)
            continue
        if agent == "cursor" or MARKER in text or "\x00" in text:
            raise ValueError(f"Conflicting instructions: {name}")
        yield name, "ab", ("\n\n" + block).encode()


def warn_ignored(root, agents, copy_pack):
    """A local installation may work while a fresh clone loses its fixtures."""
    if not (root / ".git").exists():
        return
    names = [f".de-foundation/{name.as_posix()}" for name in package_paths()] if copy_pack else []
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


def installed_modes(root, agents):
    modes = {}
    for agent in agents:
        data = existing(root, Path(ENTRIES[agent])) or b""
        if MARKER.encode() in data:
            modes[agent] = INSTRUCTION.strip().encode() in data.replace(b"\r\n", b"\n")
    return modes


def selection_for(root, args):
    selected = args.agent or ENTRIES
    if args.mode == "copy":
        return selected, True
    if args.mode == "link" and (args.agent or args.all_agents):
        return selected, False
    installed = installed_modes(root, selected)
    if args.mode == "link":
        return list(installed) or ["agents"], False
    # A new adapter inherits the active mode, even if an old snapshot was retained.
    if args.agent and not installed:
        installed = installed_modes(root, ENTRIES)
    modes = set(installed.values())
    if len(modes) > 1:
        raise ValueError("Mixed installations. Select --mode and --agent explicitly.")
    copy_pack = modes.pop() if modes else (root / ".de-foundation").exists()
    if not (args.agent or args.all_agents or copy_pack):
        selected = list(installed) or ["agents"]
    return selected, copy_pack


def replace_instructions(path, content):
    # Ghi đủ nội dung trước khi thay file chỉ dẫn riêng.
    stream = NamedTemporaryFile(dir=path.parent, delete=False)
    temp = Path(stream.name)
    try:
        with stream:
            stream.write(content)
        temp.chmod(path.stat().st_mode)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--agent", choices=ENTRIES, action="append")
    selection.add_argument("--all-agents", action="store_true",
                           help="Install or check all five adapters. New links default to AGENTS.md.")
    parser.add_argument("--mode", choices=("link", "copy"),
                        help="Use shared rules (default for new projects) or copy a portable snapshot")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    root = args.target.resolve()
    if not root.is_dir() or (root.is_relative_to(ROOT) and not root.is_relative_to(ROOT / "tmp")):
        parser.error("Use an existing project outside Foundation, or a test folder under tmp")
    agents, copy_pack = selection_for(root, args)
    changes = list(plan(root, agents, copy_pack))
    warn_ignored(root, agents, copy_pack)
    if not copy_pack and (root / ".de-foundation").exists():
        print("WARN: existing .de-foundation preserved. Check all adapters before archiving it.",
              file=sys.stderr)
    for name, operation, content in changes:
        print({"xb": "ADD", "ab": "APPEND", "wb": "RELINK"}[operation], name)
        if args.apply:
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            if operation == "wb":
                replace_instructions(path, content)
                continue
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
