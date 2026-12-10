#!/usr/bin/env python3
"""Static checks on the role's task files. Run from the role root.

Every task that downloads from the network (get_url, and the package modules
apt, dnf and package) must retry a transient error: it needs until, retries
and delay. Exits 1 and lists the offending tasks.
"""

import pathlib
import sys

import yaml

RETRY_MODULES = {"get_url", "apt", "dnf", "package"}


def walk(tasks):
    for task in tasks or []:
        if not isinstance(task, dict):
            continue
        yield task
        for key in ("block", "rescue", "always"):
            yield from walk(task.get(key))


def module_of(task):
    for key in task:
        short = key.rsplit(".", 1)[-1]
        if key in (short, "ansible.builtin." + short):
            if short in RETRY_MODULES:
                return short
    return None


def main():
    errors = []
    for path in sorted(pathlib.Path("tasks").glob("*.yml")):
        for task in walk(yaml.safe_load(path.read_text())):
            module = module_of(task)
            if module is None:
                continue
            name = task.get("name", "<unnamed>")
            missing = [k for k in ("until", "retries", "delay") if k not in task]
            if missing:
                errors.append(f"{path}: '{name}' ({module}) has no {', '.join(missing)}")
    for error in errors:
        print(error)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
