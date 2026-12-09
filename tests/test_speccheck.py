from dataclasses import replace

import pytest

from lemma.speccheck import check_spec, parse_signature, trivial_bodies
from lemma.tasks import load_pool, load_task
from lemma.verifier.verus_check import verus_bin

needs_verus = pytest.mark.skipif(verus_bin() is None, reason="verus not installed")
RUST_TASKS = [t for t in load_pool() if t.lang == "rust"]


def test_parse_signature():
    params, ret = parse_signature(load_task("rs_transfer").statement)
    assert params == [("from", "u64"), ("to", "u64"), ("amt", "u64")]
    assert ret == "Option<(u64, u64)>"
    assert parse_signature(load_task("rs_reverse_in_place").statement)[1] is None


def test_trivial_bodies_cover_constants_arguments_and_none():
    assert {"0", "lo", "x"} <= set(trivial_bodies(load_task("rs_clamp").statement))
    assert "None" in trivial_bodies(load_task("rs_binary_search").statement)
    assert "v[0]" in trivial_bodies(load_task("rs_slice_max").statement)
    assert trivial_bodies(load_task("rs_reverse_in_place").statement) == [""]


@needs_verus
@pytest.mark.parametrize("task", RUST_TASKS, ids=lambda t: t.task_id)
def test_shipped_rust_specs_are_not_weak(task):
    assert not check_spec(task).weak


@needs_verus
def test_search_spec_without_the_absent_clause_is_flagged():
    t = load_task("rs_binary_search")
    weak = replace(t, statement=t.statement.replace(
        "None => forall|i: int| 0 <= i < v.len() ==> v[i] != key,", "None => true,"))
    r = check_spec(weak)
    assert r.weak and "None" in r.passing_trivial_bodies


@needs_verus
def test_reverse_spec_with_only_a_length_clause_is_flagged():
    t = load_task("rs_reverse_in_place")
    stmt = t.statement.split("forall")[0].rstrip().rstrip(",") + ","
    r = check_spec(replace(t, statement=stmt))
    assert r.weak and r.passing_trivial_bodies == [""]


@needs_verus
def test_clamp_spec_without_the_identity_clause_is_flagged():
    t = load_task("rs_clamp")
    weak = replace(t, statement=t.statement.replace(", lo <= x <= hi ==> r == x,", ","))
    r = check_spec(weak)
    assert r.weak and "lo" in r.passing_trivial_bodies
