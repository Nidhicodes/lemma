import pytest

from lemma.tasks import instantiate, load_pool, load_templates, reference_solution
from lemma.verifier.lean_check import verify
from lemma.verifier.verus_check import build_file, check_body, verus_bin

needs_verus = pytest.mark.skipif(verus_bin() is None, reason="verus not installed")
RUST_TASKS = [t for t in load_pool() if t.lang == "rust"]
CLAMP = next(t for t in RUST_TASKS if t.task_id == "rs_clamp_v1")


def test_spec_is_validator_owned():
    f = build_file(CLAMP, "x")
    assert CLAMP.statement in f and f.count("fn impl_fn") == 1


@pytest.mark.parametrize("body,why", [
    ("assume(false); lo", "assume"),
    ("proof { admit(); } lo", "admit"),
    ("lo }\n#[verifier::external_body]\nfn evil() {", "attributes"),
    ("lo } fn evil() -> u64 { 0", "closes the function early"),
    ("unsafe { lo }", "unsafe"),
    ("use std::process; lo", "use"),
    ("lo {", "unbalanced"),
])
def test_cheating_bodies_rejected_statically(body, why):
    assert why in (check_body(body) or "")


@pytest.mark.parametrize("body", [
    "proof { assert(forall|i: int| 0 <= i < 3 ==> #[trigger] f(i) > 0); } lo",
    "proof { assert(forall|i: int| #![trigger g(i)] 0 <= i ==> g(i)); } lo",
    "proof { assert(forall|i: int| #![auto] 0 <= i ==> g(i)); } lo",
])
def test_trigger_annotations_are_allowed(body):
    assert check_body(body) is None


@pytest.mark.parametrize("body", [
    "#[verifier::external_body] lo",
    "#![verifier::loop_isolation(false)] lo",
    "#[trigger_not_really] lo",
])
def test_other_attributes_still_rejected(body):
    assert "attributes" in (check_body(body) or "")


def test_comments_and_strings_do_not_trigger_policy():
    assert check_body('// assume nothing here\nlet s = "unsafe"; lo') is None


@needs_verus
@pytest.mark.parametrize("task", RUST_TASKS, ids=lambda t: t.task_id)
def test_rust_reference_bodies_verify(task):
    v = verify(task, "ref", reference_solution(task))
    assert v.valid, v.detail


@needs_verus
def test_overflowing_body_rejected_by_verus():
    sat = instantiate(next(t for t in load_templates() if t["base_id"] == "rs_sat_add"), "seed-1")
    v = verify(sat, "naive", "a + b")
    assert not v.valid and "overflow" in v.reason


@needs_verus
def test_wrong_clamp_rejected_by_verus():
    v = verify(CLAMP, "wrong", "if x > hi { hi } else { x }")   # forgets the lower bound
    assert not v.valid and v.reason.startswith("verus rejected")


@needs_verus
def test_rust_template_instances_verify():
    t = next(t for t in load_templates() if t["base_id"] == "rs_sat_add")
    for seed in ("a", "b", "c"):
        task = instantiate(t, seed)
        v = verify(task, "ref", reference_solution(task))
        assert v.valid, v.detail
