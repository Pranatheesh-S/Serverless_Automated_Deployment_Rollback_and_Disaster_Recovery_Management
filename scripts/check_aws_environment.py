"""Check local development tools without contacting AWS."""

import os
import platform
import re
import shutil
import subprocess
import sys
from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class Check:
    name: str
    ok: bool
    detail: str


def check_command(name: str, args: list[str]) -> Check:
    executable = shutil.which(args[0])
    if executable is None:
        return Check(name, False, f"{args[0]} was not found on PATH")
    try:
        result = subprocess.run(
            [executable, *args[1:]], capture_output=True, text=True,
            timeout=15, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return Check(name, False, "Command could not complete within 15 seconds")
    if result.returncode != 0:
        return Check(name, False, f"Command exited with code {result.returncode}")
    output = (result.stdout or result.stderr).strip()
    # Display only version-shaped text, never arbitrary command output.
    version = re.search(r"\d+\.\d+(?:\.\d+)?", output)
    return Check(name, True, version.group() if version else "Available")


def check_region(environ: Mapping[str, str]) -> Check:
    region = environ.get("AWS_REGION") or environ.get("AWS_DEFAULT_REGION")
    if not region:
        return Check("Region", False, "Set AWS_DEFAULT_REGION to ap-south-1")
    if region != "ap-south-1":
        return Check("Region", False, "Environment region differs from ap-south-1")
    return Check("Region", True, "ap-south-1 (environment)")


def main() -> int:
    version = platform.python_version()
    checks = [
        Check("Python", sys.version_info[:2] == (3, 12), version),
        check_command("AWS CLI", ["aws", "--version"]),
        check_command("SAM CLI", ["sam", "--version"]),
        check_command("Node.js", ["node", "--version"]),
        check_command("npm", ["npm.cmd" if os.name == "nt" else "npm", "--version"]),
        check_command("Docker engine", ["docker", "version", "--format", "{{.Server.Version}}"]),
        check_region(os.environ),
    ]
    for check in checks:
        print(f"[{'OK' if check.ok else 'FAIL'}] {check.name}: {check.detail}")
    print("AWS identity was not checked. No AWS API calls were made.")
    return 0 if all(check.ok for check in checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())