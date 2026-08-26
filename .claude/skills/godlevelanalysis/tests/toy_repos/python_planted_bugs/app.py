import os
import sys
import json  # PLANTED: unused import (dead_code_path)

API_KEY = "sk-proj-abc123abc123abc123abc123abc123abc123abc123"  # PLANTED: hardcoded secret (security)


def ok(fn):
    base = "/data"
    p = os.path.realpath(os.path.join(base, fn))
    if not p.startswith(base):
        raise ValueError("traversal")
    return open(p).read()


def bad(fn):
    return open("/data/" + fn).read()  # PLANTED: path traversal (security)


def todo_later():  # PLANTED: empty stub (incomplete_stub)
    pass


def not_yet():  # PLANTED: NotImplementedError stub (incomplete_stub)
    raise NotImplementedError


# PLANTED: TODO without ticket (incomplete_stub)
# TODO fix this loop below

def main():
    print(sys.argv)


if __name__ == "__main__":
    main()
