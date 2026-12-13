#!/usr/bin/env python3
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

IGNORE = shutil.ignore_patterns(
    ".git", "__pycache__", "*.pyc", ".pytest_cache", ".mypy_cache"
)


def run(cmd, cwd):
    return subprocess.run(cmd, shell=True, cwd=cwd, text=True, capture_output=True)


def copy_repo(dst):
    shutil.copytree(".", dst, ignore=IGNORE)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cmd", required=True)
    args = ap.parse_args()

    mutants = json.loads(Path("mutants.json").read_text(encoding="utf-8"))
    if not isinstance(mutants, list):
        print("mutants.json must be a list", file=sys.stderr)
        return 2

    n = len(mutants)
    if n < 3:
        print("mutants.json needs at least 3 mutants", file=sys.stderr)
        return 2

    with tempfile.TemporaryDirectory() as td:
        repo = Path(td) / "repo"
        copy_repo(repo)
        p = run(args.cmd, repo)
        if p.returncode != 0:
            sys.stderr.write(p.stdout)
            sys.stderr.write(p.stderr)
            print("clean copy failed", file=sys.stderr)
            return 2

    killed = 0

    for m in mutants:
        name = m["name"]
        file = m["file"]
        find = m["find"]
        replace = m["replace"]

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td) / "repo"
            copy_repo(repo)

            target = repo / file
            text = target.read_text(encoding="utf-8")
            if text.count(find) != 1:
                print(
                    f"mutant {name}: find must occur exactly once in {file}",
                    file=sys.stderr,
                )
                return 2

            target.write_text(text.replace(find, replace, 1), encoding="utf-8")
            p = run(args.cmd, repo)
            if p.returncode != 0:
                killed += 1

    print(f"mutants killed {killed}/{n}")
    return 0 if killed == n else 1


if __name__ == "__main__":
    sys.exit(main())
