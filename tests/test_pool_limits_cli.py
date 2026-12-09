import shutil

import pytest

from lemma.cli import validate_spec
from lemma.limits import CheckBudget
from lemma.tasks import (
    instantiate, load_pool, load_templates, reference_solution, task_for_seed, tier, window_pool,
)
from lemma.verifier.lean_check import verify

needs_lean = pytest.mark.skipif(shutil.which("lean") is None, reason="lean not installed")
POOL = load_pool()


def test_pool_has_every_tier():
    assert {tier(t) for t in POOL} == {"easy", "medium", "hard"}


def test_schedule_is_deterministic_and_covers_pool():
    assert task_for_seed(POOL, "0xabc") == task_for_seed(POOL, "0xabc")
    assert {task_for_seed(POOL, f"0x{w}").task_id for w in range(200)} == {t.task_id for t in POOL}


@needs_lean
@pytest.mark.parametrize("task", POOL, ids=lambda t: t.task_id)
def test_every_task_has_a_verified_reference_solution(task):
    sol = reference_solution(task)
    assert sol is not None
    v = verify(task, "ref", sol)
    assert v.valid, v.detail


def test_templates_are_deterministic_and_vary_by_window():
    for t in load_templates():
        assert instantiate(t, "5") == instantiate(t, "5")
        assert len({instantiate(t, str(w)).task_id for w in range(20)}) > 1


def test_window_pool_adds_one_instance_per_template():
    assert len(window_pool("3")) == len(POOL) + len(load_templates())


@needs_lean
@pytest.mark.parametrize("template", load_templates(), ids=lambda t: t["base_id"])
def test_template_instances_have_verified_reference_solutions(template):
    for seed in ("0", "1"):
        task = instantiate(template, seed)
        v = verify(task, "ref", reference_solution(task))
        assert v.valid, v.detail


def test_budget_cooldown_after_timeout():
    b = CheckBudget(seconds_per_window=120, timeout_cooldown_windows=2)
    b.start_window(10)
    assert b.allowed("m", 60)[0]
    b.record("m", 60, timed_out=True)
    for w in (11, 12):
        b.start_window(w)
        assert not b.allowed("m", 60)[0]
    b.start_window(13)
    assert b.allowed("m", 60)[0]


def test_budget_caps_check_seconds_per_window():
    b = CheckBudget(seconds_per_window=100)
    b.start_window(1)
    b.record("m", 50, timed_out=False)
    assert not b.allowed("m", 60)[0]
    b.start_window(2)
    assert b.allowed("m", 60)[0]


def test_spec_validation():
    good = {"task_id": "x", "prelude": "", "statement": "∀ n, impl n = n"}
    assert validate_spec(good) == []
    assert validate_spec({"task_id": "x"})
    assert validate_spec({**good, "statement": "True"})
    assert validate_spec({**good, "prelude": "axiom bad : False"})
