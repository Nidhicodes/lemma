import os
import platform
import subprocess
import sys

import pytest

from lemma.verifier import sandbox


def run(p, timeout=30):
    return subprocess.run(p.argv, env=p.env, preexec_fn=p.preexec, capture_output=True, text=True, timeout=timeout)


def test_environment_is_scrubbed(tmp_path, monkeypatch):
    monkeypatch.setenv("LEMMA_LLM_API_KEY", "should-not-leak")
    p = sandbox.plan(["/usr/bin/env"], str(tmp_path), cpu_seconds=5, backend="rlimit")
    out = run(p).stdout
    assert "should-not-leak" not in out and "LEMMA_LLM_API_KEY" not in out
    assert f"HOME={tmp_path}" in out


def test_cpu_limit_kills_runaway_process(tmp_path):
    p = sandbox.plan([sys.executable, "-c", "while True: pass"], str(tmp_path), cpu_seconds=1, backend="rlimit")
    r = run(p, timeout=30)
    assert r.returncode < 0   # killed by signal (SIGXCPU or SIGKILL)


def test_file_size_limit(tmp_path):
    mb = sandbox.FILE_SIZE_LIMIT // (1024 * 1024) + 4
    out = tmp_path / "big"
    p = sandbox.plan(["/bin/dd", "if=/dev/zero", f"of={out}", "bs=1048576", f"count={mb}"],
                     str(tmp_path), cpu_seconds=30, backend="rlimit")
    r = run(p, timeout=60)
    assert r.returncode != 0
    assert out.stat().st_size <= sandbox.FILE_SIZE_LIMIT


def test_macos_and_bwrap_plans_wrap_the_command(tmp_path):
    m = sandbox.plan(["/bin/echo", "hi"], str(tmp_path), cpu_seconds=5, backend="macos")
    assert m.argv[:2] == ["sandbox-exec", "-f"] and "(deny network*)" in (tmp_path / "lemma.sb").read_text()
    b = sandbox.plan(["/bin/echo", "hi"], str(tmp_path), cpu_seconds=5, backend="bwrap")
    assert b.argv[0] == "bwrap" and "--unshare-all" in b.argv and b.argv[-2:] == ["/bin/echo", "hi"]


def test_unknown_backend_rejected(tmp_path):
    with pytest.raises(ValueError):
        sandbox.plan(["/bin/true"], str(tmp_path), cpu_seconds=5, backend="nope")


@pytest.mark.skipif(not sandbox._macos_works(), reason="sandbox-exec not usable here")
def test_macos_profile_blocks_network_and_outside_writes(tmp_path):
    p = sandbox.plan(["/usr/bin/curl", "-s", "-m", "5", "https://example.com"], str(tmp_path), 10, "macos")
    assert run(p).returncode != 0
    target = os.path.expanduser("~/lemma_sandbox_probe")
    p = sandbox.plan(["/usr/bin/touch", target], str(tmp_path), 10, "macos")
    assert run(p).returncode != 0 and not os.path.exists(target)
