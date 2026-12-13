import json
import shutil

import pytest

from lemma.cli import main as cli_main
from lemma.intake import SpecStore, decode_queue, encode_queue, spec_digest, spec_to_task
from lemma.tasks import load_task, reference_solution
from tests.test_neurons import WINDOW, build

needs_lean = pytest.mark.skipif(shutil.which("lean") is None, reason="lean not installed")


def clamp_spec():
    t = load_task("clamp")
    return {"prelude": t.prelude, "statement": t.statement, "lang": "lean", "difficulty": 0.5}


def test_digest_is_canonical_and_store_rejects_swaps(tmp_path):
    spec = clamp_spec()
    store = SpecStore(str(tmp_path))
    d = store.put(spec)
    assert d == spec_digest({**spec, "extra": "ignored"}) and store.get(d) == json.loads((tmp_path / f"{d}.json").read_text())
    tampered = {**spec, "statement": "True"}
    (tmp_path / f"{d}.json").write_text(json.dumps(tampered))
    assert store.get(d) is None


def test_queue_encoding():
    d = "a" * 64
    assert decode_queue(encode_queue([d, "b" * 64])) == [d, "b" * 64]
    assert decode_queue("lemma1|t|" + d) == [] and decode_queue(None) == []
    with pytest.raises(ValueError):
        encode_queue(["x"])
    with pytest.raises(ValueError):
        encode_queue([d] * 8)
    assert len(encode_queue([d] * 7).encode()) <= 512


@needs_lean
def test_queued_customer_spec_is_scheduled_solved_and_delivered(tmp_path):
    spec = clamp_spec()
    store = SpecStore(str(tmp_path / "specs"))
    digest = store.put(spec)
    task = spec_to_task(spec)
    solution = reference_solution(load_task("clamp"))
    chain, miners, v = build({"honest": lambda t: solution if t.task_id == task.task_id else None}, [])
    chain.owner = "owner"
    chain.raw["owner"] = encode_queue([digest])
    for m in miners.values():
        m.spec_store = store
    v.spec_store, v.deliveries = store, str(tmp_path / "out")
    chain.now = 5
    assert miners["honest"].step() == task.task_id
    chain.now = WINDOW + 1
    report = v.run_window(0)
    assert report["task"] == task.task_id and report["weights"] == {1: pytest.approx(1.0)}
    delivered = json.loads(open(report["delivered"]).read())
    assert delivered["solution"] == solution and delivered["certificate"]["task_digest"] == task.digest()


def test_without_a_queue_templates_are_used(tmp_path):
    chain, miners, v = build({"m": reference_solution}, [])
    from lemma.tasks import load_templates
    miners["m"].templates = load_templates()
    miners["m"].spec_store = SpecStore(str(tmp_path))
    chain.now = 5
    assert not miners["m"].step().startswith("cust_")


def test_submit_rejects_weak_rust_spec(tmp_path, capsys):
    from lemma.verifier.verus_check import verus_bin
    if verus_bin() is None:
        pytest.skip("verus not installed")
    t = load_task("rs_binary_search")
    weak = {"prelude": "", "lang": "rust",
            "statement": t.statement.replace("None => forall|i: int| 0 <= i < v.len() ==> v[i] != key,", "None => true,")}
    f = tmp_path / "weak.json"
    f.write_text(json.dumps(weak))
    assert cli_main(["submit", str(f), "--store", str(tmp_path / "s")]) == 2
    assert not (tmp_path / "s").exists()
    f.write_text(json.dumps({**weak, "statement": t.statement}))
    assert cli_main(["submit", str(f), "--store", str(tmp_path / "s")]) == 0
    assert "SUBMITTED" in capsys.readouterr().out


@needs_lean
def test_delivered_spec_is_not_paid_twice(tmp_path):
    spec = clamp_spec()
    store = SpecStore(str(tmp_path / "specs"))
    digest = store.put(spec)
    task = spec_to_task(spec)
    solution = reference_solution(load_task("clamp"))
    chain, miners, v = build({"honest": lambda t: solution if t.task_id == task.task_id else None}, [])
    chain.raw["owner"] = encode_queue([digest])
    for m in miners.values():
        m.spec_store = store
    v.spec_store, v.deliveries, v.reports = store, str(tmp_path / "out"), str(tmp_path / "r.jsonl")
    chain.now = 5
    miners["honest"].step()
    chain.now = WINDOW + 5
    first = v.run_window(0)
    miners["honest"].step()
    chain.now = 2 * WINDOW + 1
    second = v.run_window(1)
    assert first["delivered"] and first["scores"] == {1: 0.5}
    assert second["already_delivered"] and second["scores"] == {}
    assert len(open(tmp_path / "r.jsonl").read().splitlines()) == 2
