#!/usr/bin/env python3
"""Report the changes on a branch that weaken a test gate.

    test-weakening.py <base>            the working tree (committed and not) against <base>
    test-weakening.py <base> <head>     commit <head> against <base>, no working tree needed

Run it from inside the repository. It uses the same detection as hooks/test-guard.sh, so it
also sees the changes the hook cannot: a file removed with git rm, an edit made with sed.
A rename keeps its count across the move, so a test that only moved is not reported.

Exit 0 with "none" when nothing is found, 1 with one line per finding, 2 on a git error.
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "hooks", "lib"))
import test_weakening  # noqa: E402


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, errors="replace")


def relevant(path):
    norm = path.replace(os.sep, "/")
    return (test_weakening.is_test_file(norm) or test_weakening.is_gate_config(norm)
            or os.path.basename(norm) == "package.json")


def show(rev, path):
    r = git("show", f"{rev}:{path}")
    return r.stdout if r.returncode == 0 else ""


def main(argv):
    if len(argv) not in (2, 3):
        sys.stderr.write(__doc__)
        return 2
    base = argv[1]
    head = argv[2] if len(argv) == 3 else None
    if head:
        mb = git("merge-base", base, head)
        if mb.returncode != 0:
            sys.stderr.write(mb.stderr)
            return 2
        r = git("diff", "--name-status", "-M", mb.stdout.strip(), head)
        start = mb.stdout.strip()
    else:
        mb = git("merge-base", base, "HEAD")
        start = mb.stdout.strip() if mb.returncode == 0 else base
        r = git("diff", "--name-status", "-M", start)
    if r.returncode != 0:
        sys.stderr.write(r.stderr)
        return 2
    root = git("rev-parse", "--show-toplevel").stdout.strip()

    def new_text(path):
        if head:
            return show(head, path)
        try:
            with open(os.path.join(root, path), errors="replace") as f:
                return f.read()
        except Exception:
            return ""

    findings = []
    for line in r.stdout.splitlines():
        parts = line.split("\t")
        status = parts[0]
        if not any(relevant(p) for p in parts[1:]):
            continue
        if status.startswith("R") and len(parts) == 3:
            old_path, path = parts[1], parts[2]
            findings += test_weakening.compare(path, show(start, old_path), new_text(path))
        elif status == "D":
            findings += test_weakening.compare(parts[1], show(start, parts[1]), "", deleted=True)
        elif len(parts) >= 2:
            findings += test_weakening.compare(parts[-1], show(start, parts[-1]), new_text(parts[-1]))

    # A test that moved to another file shows as removed here. Say how many test cases the
    # same change added elsewhere, so the reader can tell a move from a deletion.
    added_elsewhere = {}
    for line in r.stdout.splitlines():
        parts = line.split("\t")
        path = parts[-1]
        if parts[0] == "D" or not test_weakening.is_test_file(path.replace(os.sep, "/")):
            continue
        before_path = parts[1] if parts[0].startswith("R") else path
        before = test_weakening.count(test_weakening.TESTS, path, "" if parts[0] == "A" else show(start, before_path))
        after = test_weakening.count(test_weakening.TESTS, path, new_text(path))
        if after > before:
            added_elsewhere[path] = after - before
    for f in findings:
        if f["kind"] == "tests_removed":
            extra = sum(n for p, n in added_elsewhere.items() if p != f["path"])
            if extra:
                f["detail"] += f"; the same change adds {extra} test cases in other files (a move?)"

    # Untracked new files cannot remove a test, so the working-tree diff above is enough.
    if not findings:
        print("none")
        return 0
    for f in findings:
        print(f"{f['kind']}\t{f['path']}\t{f['detail']}")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
