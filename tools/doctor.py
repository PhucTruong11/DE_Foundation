"""Kiểm tra project và cấu hình Foundation tại chỗ, không chạy code dự án."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

if __package__:
    from . import adopt, memory, route
else:
    import adopt
    import memory
    import route


def git(root, *args):
    if not (root / ".git").exists():
        return None
    try:
        result = subprocess.run(["git", *args], cwd=root, capture_output=True, timeout=8)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout.decode("utf-8", errors="replace").strip() if result.returncode == 0 else None


def signals(root):
    files = []
    snippets = []
    for name in (
        "README.md",
        "requirements.txt",
        "requirements.in",
        "requirements.lock.txt",
        "pyproject.toml",
        "dbt/dbt_project.yml",
        "dbt_project.yml",
        "docs/ingestion-runbook.md",
        "docs/guides/testing.md",
        "docs/architecture/data_flow.md",
    ):
        path = root / name
        if path.is_file() and path.resolve() == path:
            files.append(name)
            with path.open("rb") as stream:
                snippets.append(stream.read(16384).decode("utf-8", errors="ignore").casefold())
    text = " ".join(snippets)
    terms = {
        "Python": ("python", "pyproject.toml", "requirements.txt"),
        "PostgreSQL": ("postgres", "psycopg"),
        "DuckDB": ("duckdb",),
        "dbt": ("dbt", "dbt_project.yml", "dbt/dbt_project.yml"),
        "Airflow": ("airflow",),
        "Parquet": ("parquet",),
        "ClickHouse": ("clickhouse",),
        "Streamlit": ("streamlit",),
    }
    stack = [key for key, markers in terms.items() if any(t in text or t in files for t in markers)]
    # Tên thư mục và nhãn ghép như Payments/Meme có thể trùng tên ngành.
    domains = route.domains(route.PATH_RE.sub(" ", text))
    tags = ["events" if name == "product" else name for name in domains]
    layers = [
        name
        for name in ("bronze", "silver", "gold")
        if (root / "dbt/models" / name).is_dir() or (root / "models" / name).is_dir()
    ]
    checks = []
    for name in ("dbt/models", "models", "tests", "tests/unit", "tests/integration"):
        folder = root / name
        if not folder.is_dir() or folder.resolve() != folder:
            continue
        if name.endswith("models"):
            for pattern in ("*.yml", "*/schema.yml"):
                checks.extend(
                    p.relative_to(root).as_posix()
                    for p in sorted(folder.glob(pattern))[:8]
                    if p.resolve() == p and p.is_file()
                )
        else:
            for p in sorted(folder.glob("test_*.py"))[:40]:
                if p.resolve() != p or not p.is_file():
                    continue
                with p.open("rb") as stream:
                    body = stream.read(65536).lower()
                if b"replay" in body or b"watermark" in body:
                    checks.append(p.relative_to(root).as_posix())
    return dict(files=files, stack=stack, domains=tags, domain_guides=list(map(route.domain_ref, domains)),
                model_folders=layers, check_candidates=checks)


def diagnose(root, agents=None, strict=False):
    root = root.resolve()
    if not root.is_dir():
        raise ValueError("Thư mục dự án không tồn tại")
    info = signals(root)
    installed = adopt.installed_modes(root, agents or adopt.ENTRIES)
    selected = list(dict.fromkeys(agents or ["agents", *installed]))
    paths = [adopt.ENTRIES[key] for key in selected]
    if any(installed.values()):
        paths.extend(f".de-foundation/{p.as_posix()}" for p in adopt.package_paths())
    tree = git(root, "ls-tree", "-r", "--name-only", "HEAD", "--", *paths)
    committed = None if tree is None else tree.splitlines()
    status = {}
    for name in selected:
        if name not in installed:
            status[name] = "missing"
            continue
        copy = installed[name]
        try:
            drift = next(adopt.plan(root, [name], copy), None)
            status[name] = "drift" if drift else ("copy" if copy else "link")
        except ValueError:
            status[name] = "drift"
    warnings = []
    if committed is None:
        warnings.append("HEAD chưa kiểm được")
    else:
        warnings.extend(f"Thiếu trong HEAD · {p}" for p in paths if p not in committed)
        changed = git(root, "diff", "--no-ext-diff", "--name-only", "HEAD", "--", *paths)
        if changed is None:
            warnings.append("Chưa xác minh khác biệt với HEAD")
        elif changed:
            warnings.extend(f"Khác HEAD · {p}" for p in changed.splitlines())
    if len(set(installed.values())) > 1:
        warnings.append("Dùng lẫn link và copy")
    if "link" in status.values():
        info["requires_shared_checkout"] = True
    dirty = git(adopt.ROOT, "status", "--porcelain")
    # Only explicitly tagged lessons transfer on stack alone, regardless of repo name.
    signals_for_lessons = set(info["domains"]) | {f"stack:{s.casefold()}" for s in info["stack"]}
    conditions = {
        row["id"]: {field: row[field] for field in ("project", "risk", "applies", "exclude")}
        for row in memory.find(memory.lessons())
        if row["project"].casefold() == root.name.casefold()
        or signals_for_lessons.intersection(row["tags"])
    }
    ok = all(v in ("link", "copy") for v in status.values())
    return dict(
        project=root.name,
        head=git(root, "rev-parse", "HEAD"),
        foundation=git(adopt.ROOT, "rev-parse", "HEAD"),
        foundation_dirty=None if dirty is None else bool(dirty),
        signals=info,
        agents=status,
        warnings=warnings,
        lessons=list(conditions),
        lesson_conditions=conditions,
        status="PASS" if ok and not (strict and warnings) else "FAIL",
        data="NOT_RUN",
        runtime="NOT_RUN",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--agent", action="append", choices=adopt.ENTRIES)
    group.add_argument("--all-agents", action="store_true")
    parser.add_argument(
        "--strict", action="store_true", help="Báo lỗi nếu thiếu bằng chứng Git hoặc lẫn chế độ"
    )
    args = parser.parse_args()
    try:
        result = diagnose(args.target, adopt.ENTRIES if args.all_agents else args.agent, args.strict)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result["status"] != "PASS")


if __name__ == "__main__":
    sys.exit(main())
