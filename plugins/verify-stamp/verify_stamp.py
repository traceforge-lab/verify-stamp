"""Run and verify project checks against a fingerprint of a Git worktree."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile


def git(*args, cwd=None, check=True):
    return subprocess.run(
        ["git", *args], cwd=cwd, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, check=check,
    )


def fingerprint(root):
    digest = hashlib.sha256()

    def add(data):
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)

    index = git("ls-files", "--stage", "-z", cwd=root).stdout
    if any(entry.startswith(b"160000 ") for entry in index.split(b"\0")):
        raise ValueError("Git submodules are unsupported")
    head = git("rev-parse", "--verify", "--quiet", "HEAD", cwd=root, check=False)
    if head.returncode not in (0, 1):
        raise subprocess.CalledProcessError(head.returncode, head.args, stderr=head.stderr)
    add(head.stdout.strip())
    add(index)
    paths = git("ls-files", "--cached", "--others", "--exclude-standard", "-z", cwd=root).stdout
    for raw_path in sorted(set(paths.rstrip(b"\0").split(b"\0")) - {b""}):
        path = root / os.fsdecode(raw_path)
        add(raw_path)
        try:
            mode = path.lstat().st_mode
        except (FileNotFoundError, NotADirectoryError):
            add(b"missing")
            continue
        if stat.S_ISLNK(mode):
            add(b"symlink")
            add(os.fsencode(os.readlink(path)))
        elif stat.S_ISREG(mode):
            add(b"executable" if mode & stat.S_IXUSR else b"file")
            contents = hashlib.sha256()
            with path.open("rb") as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    contents.update(block)
            add(contents.digest())
        else:
            raise ValueError(f"unsupported worktree entry: {path.relative_to(root)}")
    return digest.hexdigest()


def load_plan(root):
    raw = (root / ".verify-stamp.json").read_bytes()
    plan = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(plan, dict) or not isinstance(plan.get("checks"), dict) or not plan["checks"]:
        raise ValueError("the plan must contain a nonempty checks object")
    for name, argv in plan["checks"].items():
        if not re.fullmatch(r"[a-z][a-z0-9-]{0,39}", name):
            raise ValueError(f"invalid check name: {name!r}")
        if not isinstance(argv, list) or not argv or not all(
            isinstance(arg, str) and "\0" not in arg for arg in argv
        ) or not argv[0]:
            raise ValueError(f"{name}: expected a nonempty list of command arguments")
    return raw, plan["checks"]


def atomic_write(path, data):
    path.parent.mkdir(exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2)
            stream.write("\n")
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def receipt_state(receipt, snapshot, plan_digest):
    if not isinstance(receipt, dict) or receipt.get("version") != 1:
        return "invalid"
    if receipt.get("plan") != plan_digest:
        return "stale"
    if receipt.get("before") != snapshot or receipt.get("after") != snapshot:
        return "stale"
    exit_code = receipt.get("exit_code")
    if type(exit_code) is not int:
        return "invalid"
    return "passed" if exit_code == 0 else "failed"


def status(directory, checks, snapshot, plan_digest):
    results = {}
    for name in checks:
        try:
            receipt = json.loads((directory / f"{name}.json").read_text(encoding="utf-8"))
        except FileNotFoundError:
            results[name] = {"state": "missing"}
        except (UnicodeError, ValueError):
            results[name] = {"state": "invalid"}
        else:
            state = receipt_state(receipt, snapshot, plan_digest)
            results[name] = {"state": state}
            if state in ("passed", "failed"):
                results[name]["exit_code"] = receipt["exit_code"]
    print(json.dumps({"checks": results}, indent=2))
    return int(any(result["state"] != "passed" for result in results.values()))


def run_check(root, receipt_path, argv, before, plan_digest):
    command = argv[0]
    if os.path.dirname(command):
        command = str(root / command)
    executable = shutil.which(command)
    if executable is None:
        raise ValueError(f"command not found: {argv[0]}")
    if os.name == "nt" and Path(executable).suffix.lower() in (".cmd", ".bat"):
        raise ValueError("use a native executable or call the script through its interpreter")
    pending = {"version": 1, "plan": plan_digest, "before": before, "after": None}
    atomic_write(receipt_path, pending)
    result = subprocess.run([str(Path(executable).absolute()), *argv[1:]], cwd=root, check=False)
    after = fingerprint(root)
    current_plan, _ = load_plan(root)
    same_plan = hashlib.sha256(current_plan).hexdigest() == plan_digest
    atomic_write(receipt_path, {
        **pending, "after": after if same_plan else None, "exit_code": result.returncode,
        "finished_at": datetime.now(timezone.utc).isoformat(),
    })
    state = "stale" if before != after or not same_plan else (
        "passed" if result.returncode == 0 else "failed"
    )
    print(f"verify-stamp: {receipt_path.stem} {state} (command exit {result.returncode})", file=sys.stderr)
    return int(state != "passed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("status")
    run_parser = commands.add_parser("run")
    run_parser.add_argument("name")
    args = parser.parse_args()
    try:
        root = Path(os.fsdecode(git("rev-parse", "--show-toplevel").stdout.rstrip(b"\r\n")))
        git_dir = Path(os.fsdecode(git("rev-parse", "--absolute-git-dir", cwd=root).stdout.rstrip(b"\r\n")))
        directory = git_dir / "verify-stamp"
        plan_bytes, checks = load_plan(root)
        plan_digest = hashlib.sha256(plan_bytes).hexdigest()
        if args.action == "run" and args.name not in checks:
            raise ValueError(f"unknown check: {args.name!r}")
        snapshot = fingerprint(root)
        if args.action == "status":
            return status(directory, checks, snapshot, plan_digest)
        return run_check(root, directory / f"{args.name}.json", checks[args.name], snapshot, plan_digest)
    except subprocess.CalledProcessError as error:
        print(f"verify-stamp: {os.fsdecode(error.stderr or b'Git command failed').strip()}", file=sys.stderr)
    except (OSError, ValueError) as error:
        print(f"verify-stamp: {error}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
