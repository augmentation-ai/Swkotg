#!/usr/bin/env python3
"""Run the trusted evaluator against a data-only submission."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sdk"))
from realm import Rejected, decode, qualify, read_file


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("bundle")
    parser.add_argument("--policy", required=True)
    parser.add_argument("--registration", required=True)
    args = parser.parse_args()
    try:
        policy = decode(read_file(args.policy))
        reg = read_file(args.registration)
        result = qualify(read_file(args.bundle, True), policy, reg)
    except (OSError, ValueError, RecursionError, subprocess.SubprocessError) as err:
        reason = str(err) if isinstance(err, Rejected) else "unavailable or malformed"
        print(json.dumps(dict(result="QUARANTINE", reason=reason, live_admission=False)))
        return 65
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
