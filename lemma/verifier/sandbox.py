"""Run the Lean checker with no network, no secrets and bounded resources.

Backends, picked by LEMMA_SANDBOX (default `auto`):
- `bwrap`: Linux, bubblewrap. Read-only root, private /tmp, no network. Recommended for validators.
- `macos`: sandbox-exec profile denying network and writes outside the work directory.
- `rlimit`: resource limits and a scrubbed environment only. Used when neither of the above works.
- `none`: no isolation (tests and debugging only).

Every backend scrubs the environment, so API keys and wallet paths never reach the checker.
"""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

MACOS_PROFILE = """(version 1)
(allow default)
(deny network*)
(deny file-write* (require-not (subpath (param "WORK"))))
"""

FILE_SIZE_LIMIT = 64 * 1024 * 1024
LINUX_MEMORY_LIMIT = 8 * 1024 * 1024 * 1024


@dataclass(frozen=True)
class Plan:
    backend: str
    argv: list[str]
    env: dict[str, str]
    preexec: Callable[[], None] | None


def clean_env(workdir: str, lean_bin: str) -> dict[str, str]:
    env = {
        "PATH": f"{Path(lean_bin).parent}:/usr/bin:/bin",
        "HOME": workdir,
        "LANG": "C.UTF-8",
    }
    elan_home = os.environ.get("ELAN_HOME") or str(Path.home() / ".elan")
    if Path(elan_home).exists():
        env["ELAN_HOME"] = elan_home   # the `lean` shim needs this once HOME is the work directory
    return env


def _limits(cpu_seconds: int) -> Callable[[], None]:
    def apply() -> None:
        import resource

        resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds))
        resource.setrlimit(resource.RLIMIT_FSIZE, (FILE_SIZE_LIMIT, FILE_SIZE_LIMIT))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        if platform.system() == "Linux":
            resource.setrlimit(resource.RLIMIT_AS, (LINUX_MEMORY_LIMIT, LINUX_MEMORY_LIMIT))
        os.setsid()

    return apply


def _macos_works() -> bool:
    if platform.system() != "Darwin" or not shutil.which("sandbox-exec"):
        return False
    try:
        r = subprocess.run(["sandbox-exec", "-p", "(version 1)(allow default)", "/usr/bin/true"],
                           capture_output=True, timeout=10)
        return r.returncode == 0
    except Exception:
        return False


def choose_backend() -> str:
    wanted = os.environ.get("LEMMA_SANDBOX", "auto")
    if wanted != "auto":
        return wanted
    if platform.system() == "Linux" and shutil.which("bwrap"):
        return "bwrap"
    if _macos_works():
        return "macos"
    return "rlimit"


def plan(cmd: list[str], workdir: str, cpu_seconds: int, backend: str | None = None) -> Plan:
    backend = backend or choose_backend()
    env = clean_env(workdir, cmd[0])
    if backend == "none":
        return Plan(backend, cmd, env, None)
    limits = _limits(cpu_seconds)
    if backend == "rlimit":
        return Plan(backend, cmd, env, limits)
    if backend == "macos":
        profile = Path(workdir) / "lemma.sb"
        profile.write_text(MACOS_PROFILE)
        return Plan(backend, ["sandbox-exec", "-f", str(profile), "-D", f"WORK={workdir}", *cmd], env, limits)
    if backend == "bwrap":
        argv = [
            "bwrap", "--unshare-all", "--die-with-parent", "--new-session",
            "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp",
            "--bind", workdir, workdir, "--chdir", workdir, *cmd,
        ]
        return Plan(backend, argv, env, limits)
    raise ValueError(f"unknown LEMMA_SANDBOX backend '{backend}'")
