import shutil
from dataclasses import replace

import pytest

from lemma import bugdemo
from lemma.certificate import issue, recheck
from lemma.miners import reference
from lemma.tasks import load_task, reference_solution

pytestmark = pytest.mark.skipif(shutil.which("lean") is None, reason="lean not installed")
TASK = load_task("clamp")


def test_certificate_issue_and_recheck():
    sol = reference_solution(TASK)
    cert = issue(TASK, sol, checked_by="test")
    assert cert is not None and cert.task_digest == TASK.digest()
    assert recheck(cert, TASK, sol)[0]


def test_recheck_rejects_tampered_solution_or_task():
    sol = reference_solution(TASK)
    cert = issue(TASK, sol, checked_by="test")
    assert not recheck(cert, TASK, sol + "\n-- edited\n")[0]
    assert not recheck(cert, replace(TASK, statement="True"), sol)[0]


def test_no_certificate_for_invalid_solution():
    assert issue(load_task("insertion_sort"), reference.proof_hole(), checked_by="test") is None


def test_bug_passes_tests_but_spec_refutes_it():
    r = bugdemo.run()
    assert r["unit_tests_pass"] and r["spec_refuted"]
    assert r["counterexample_output"] == "[1]"
