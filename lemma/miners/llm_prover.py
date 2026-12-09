"""Honest miner: an LLM writes a Lean solution, Lean checks it, errors go back to the LLM.

Works with any OpenAI-compatible chat API. Configure with environment variables:
LEMMA_LLM_BASE_URL (e.g. https://api.openai.com/v1), LEMMA_LLM_API_KEY, LEMMA_LLM_MODEL.

    python -m lemma.miners.llm_prover insertion_sort
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from lemma.protocol import Task, Verdict
from lemma.verifier.lean_check import verify

SYSTEM_PROMPT = """You write Lean 4 code that the Lean kernel must accept. Only Lean's core \
library is available: no imports, no Mathlib.

The validator builds one file: its own prelude, then your code, then
  theorem __lemma_check : <statement> := <proof name>
so your theorem must prove exactly the given statement.

Rules your code must follow, or it is rejected before checking:
- Define `def impl` and prove `theorem <proof name> : <statement>`.
- Do not redefine anything from the prelude.
- Never use: sorry, admit, axiom, native_decide, import, open, namespace, section, set_option,
  notation, macro, syntax, instance, attribute, @[...], unsafe, opaque, extern, implemented_by, #eval.
- Write helper lemmas as needed. Give every helper a unique name (for example `lm_insert`),
  never a name core Lean already uses such as `insert`, `sort` or `merge`.
- Keep the code short: no comments, no explanation.

Reply with exactly one ```lean code block and nothing else."""


LOG_DIR = Path(__file__).resolve().parents[2] / "work"   # gitignored


class ChatModel(Protocol):
    def complete(self, messages: list[dict]) -> str: ...


class OpenAICompatible:
    def __init__(
        self, base_url: str, api_key: str, model: str, timeout_s: int = 180,
        max_output_tokens: int | None = None, reasoning_effort: str | None = None,
    ):
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.api_key = api_key
        self.model = model
        self.timeout_s = timeout_s
        self.max_output_tokens = max_output_tokens
        self.reasoning_effort = reasoning_effort
        self.prompt_tokens = 0
        self.completion_tokens = 0

    @classmethod
    def from_env(cls) -> "OpenAICompatible":
        missing = [k for k in ("LEMMA_LLM_BASE_URL", "LEMMA_LLM_API_KEY", "LEMMA_LLM_MODEL") if not os.environ.get(k)]
        if missing:
            raise SystemExit(f"set {', '.join(missing)}")
        max_out = os.environ.get("LEMMA_LLM_MAX_OUTPUT_TOKENS", "6000")
        return cls(
            os.environ["LEMMA_LLM_BASE_URL"], os.environ["LEMMA_LLM_API_KEY"], os.environ["LEMMA_LLM_MODEL"],
            max_output_tokens=int(max_out) if max_out else None,
            reasoning_effort=os.environ.get("LEMMA_LLM_REASONING_EFFORT", "low") or None,
        )

    def complete(self, messages: list[dict], max_rate_waits: int = 6, max_wait_s: float = 120.0) -> str:
        for _ in range(max_rate_waits):
            try:
                return self._post(messages)
            except RateLimited as e:
                if e.wait_s > max_wait_s:
                    # A wait this long means a daily or hourly quota, not a per-minute burst.
                    print(f"rate limit wants {e.wait_s:.0f}s; quota likely exhausted, stopping", file=sys.stderr)
                    raise
                print(f"rate limited, waiting {e.wait_s:.1f}s", file=sys.stderr)
                time.sleep(e.wait_s)
        return self._post(messages)

    def _post(self, messages: list[dict]) -> str:
        payload: dict = {"model": self.model, "messages": messages, "temperature": 0.2}
        if self.max_output_tokens:
            payload["max_completion_tokens"] = self.max_output_tokens
        if self.reasoning_effort:
            payload["reasoning_effort"] = self.reasoning_effort
        body = json.dumps(payload).encode()
        req = urllib.request.Request(
            self.url, data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
                # Some providers' firewalls block urllib's default user agent.
                "User-Agent": "lemma-miner/0.1",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                data = json.loads(resp.read())
            usage = data.get("usage") or {}
            self.prompt_tokens += int(usage.get("prompt_tokens") or 0)
            self.completion_tokens += int(usage.get("completion_tokens") or 0)
            choice = data["choices"][0]
            content = choice["message"].get("content") or ""
            if choice.get("finish_reason") == "length":
                raise Truncated(content)
            return content
        except urllib.error.HTTPError as e:
            text = e.read().decode(errors="replace")
            if e.code == 429:
                raise RateLimited(_retry_after(e.headers.get("Retry-After"), text)) from None
            raise SystemExit(f"LLM API error {e.code}: {text[:500]}") from None


class Truncated(Exception):
    """The model hit its output limit before finishing the reply."""

    def __init__(self, partial: str):
        super().__init__("reply truncated at the output token limit")
        self.partial = partial


class RateLimited(Exception):
    def __init__(self, wait_s: float):
        super().__init__(f"rate limited for {wait_s}s")
        self.wait_s = wait_s


def _retry_after(header: str | None, body: str) -> float:
    try:
        return float(header) + 0.5
    except (TypeError, ValueError):
        pass
    m = re.search(r"try again in (?:(\d+)m)?([\d.]+)s", body)
    if m:
        return int(m.group(1) or 0) * 60 + float(m.group(2)) + 0.5
    return 10.0


@dataclass
class ProverResult:
    solution: str | None
    attempts: list[Verdict] = field(default_factory=list)
    rate_limited: bool = False

    @property
    def solved(self) -> bool:
        return self.solution is not None


def extract_lean(reply: str) -> str:
    blocks = re.findall(r"```(?:lean4?|rust|)\s*\n(.*?)```", reply, re.DOTALL)
    return (blocks[-1] if blocks else reply).strip() + "\n"


def complete_block(reply: str) -> bool:
    return re.search(r"```(?:lean4?|rust|)\s*\n.*?```", reply, re.DOTALL) is not None


RUST_SYSTEM_PROMPT = """You write the body of a Rust function verified with Verus. The validator \
owns the signature and its requires/ensures; your body is placed inside it. Write only the body: \
no signature, no outer braces. Never use assume, admit, attributes, unsafe, use, mod or macros. \
Avoid arithmetic that can overflow.

Verus syntax rules:
- Running code uses machine types (usize, u64). `int` and `nat` exist only inside specs
  (invariants, ensures, forall/exists), never as types of `let` variables.
- A loop takes ONE `invariant` keyword followed by comma-separated clauses, then an optional
  `decreases`, all BEFORE the opening brace:

    let mut i: usize = 0;
    while i < v.len()
        invariant
            i <= v.len(),
            forall|j: int| 0 <= j < i ==> v[j] <= m,
        decreases v.len() - i,
    {
        i = i + 1;
    }

- Inside specs, index a Vec with an int directly: `v[j]`, not `v[j as usize]`.
- If Verus cannot infer a quantifier trigger, mark one term with `#[trigger]`. That and
  `#![trigger ...]` / `#![auto]` are the only attributes allowed.
- Use `proof { ... }` blocks with `assert(...)` and `assert forall|x| ... by { ... }` to guide
  the verifier; `let ghost s = v@;` snapshots a value for later reasoning.
- Standard-library helpers like `dedup`, `sort` or `iter().sum()` have no Verus spec; write
  the loop yourself.

Reply with exactly one ```rust code block and nothing else."""


def task_prompt(task: Task) -> str:
    if task.lang == "rust":
        return f"Function signature and spec:\n```rust\n{task.statement}\n```\nWrite the body.\n"
    return (
        f"Prelude (already in the file):\n```lean\n{task.prelude}\n```\n\n"
        f"Proof name: {task.proof_name}\n"
        f"Statement: {task.statement}\n"
    )


# Lean error patterns that small models keep repeating, with the fix spelled out.
HINTS = [
    (r"Invalid simp theorem: Expected a proposition|_root_\.insert",
     "A helper's name clashes with a core Lean name, so simp and the goals use the wrong one. "
     "Rename every helper with a unique prefix, e.g. `lm_insert`."),
    (r"Unknown (identifier|constant) `",
     "That name does not exist in core Lean (it is probably from Mathlib). For arithmetic and "
     "order goals on Nat, replace lemma calls with `by omega`; to case split use `Nat.le_total` "
     "or `by_cases h : a ≤ b`."),
    (r"Function expected at",
     "That lemma is not a function of the arguments you gave it (it may be an `↔` or take "
     "implicit arguments). Prefer `by omega` or `by simp` for that step."),
    (r"invariant [^\n]*\n[^\n]*\^|expected curly braces|unexpected token, expected `;`",
     "Verus loop syntax: write `while cond` then ONE `invariant` keyword followed by comma-"
     "separated clauses, then `decreases expr,`, and only then `{`. Never repeat `invariant` "
     "per line and never put invariants inside the loop body."),
    (r"could not automatically infer triggers",
     "Annotate the quantifier with a trigger: put `#[trigger]` on one term that mentions every "
     "bound variable, e.g. `forall|i: int| 0 <= i < n ==> #[trigger] v[i] <= m`. Only "
     "#[trigger], #![trigger ...] and #![auto] are allowed; other attributes are rejected."),
    (r"is not supported \(note: you may be able to add a Verus",
     "That standard-library method has no Verus specification. Write the loop yourself."),
    (r"(ghost|spec) (code|type)|cannot use type `int`|`int` .* in exec|non-ghost|can only be used in ghost code",
     "`int` and `nat` are spec-only. Use usize or u64 for variables in running code."),
    (r"Dependent elimination failed",
     "Do induction on the list argument, or on the `Sorted` proof with `induction h`, not with `cases` on a computed term."),
]


def lean_errors(detail: str, max_errors: int = 8) -> str:
    """Keep only error messages, dropping warnings and linter notes."""
    blocks = re.split(r"\n(?=\S*Check\.lean:\d+:\d+: )", detail)
    errors = [b.strip() for b in blocks if re.match(r"\S*Check\.lean:\d+:\d+: error", b.strip())]
    return "\n".join(errors[:max_errors]) if errors else detail


def feedback(v: Verdict) -> str:
    msg = f"Rejected: {v.reason}"
    if v.reason.startswith("reply truncated"):
        msg += ". Your reply ran out of space. Write a shorter solution with no comments."
    if v.detail:
        errors = lean_errors(v.detail)
        msg += f"\n\nLean errors:\n{errors}"
        hints = [h for pat, h in HINTS if re.search(pat, v.detail)]
        if hints:
            msg += "\n\nHow to fix:\n" + "\n".join(f"- {h}" for h in hints)
    return msg + "\n\nFix it and reply with the full corrected code block."


def _log(path: Path | None, record: dict) -> None:
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(record) + "\n")


def prove(
    task: Task, model: ChatModel, max_attempts: int = 6, lean_bin: str | None = None,
    log_path: Path | None = None,
) -> ProverResult:
    system = RUST_SYSTEM_PROMPT if task.lang == "rust" else SYSTEM_PROMPT
    base = [{"role": "system", "content": system}, {"role": "user", "content": task_prompt(task)}]
    messages = base
    result = ProverResult(None)
    for i in range(max_attempts):
        try:
            reply = model.complete(messages)
        except Truncated as t:
            reply = t.partial
        except RateLimited:
            print("still rate limited after retries; stopping", file=sys.stderr)
            result.rate_limited = True
            break
        if not reply.strip():
            solution = reply
            v = Verdict("self", False, "empty reply: the model used its whole output limit on reasoning")
        elif not complete_block(reply):
            solution = reply
            v = Verdict("self", False, "reply truncated or has no complete ```lean block")
        else:
            solution = extract_lean(reply)
            v = verify(task, "self", solution, lean_bin)
        result.attempts.append(v)
        print(f"attempt {i + 1}: {'ok' if v.valid else v.reason[:100]}", file=sys.stderr)
        _log(log_path, {
            "task": task.task_id, "attempt": i + 1, "reply": reply, "solution": solution,
            "valid": v.valid, "reason": v.reason, "detail": v.detail,
        })
        if v.valid:
            result.solution = solution
            return result
        # Only the latest attempt and its error, so request size stays flat across retries.
        messages = base + [{"role": "assistant", "content": reply}, {"role": "user", "content": feedback(v)}]
    return result


def main() -> None:
    from lemma.tasks import load_task

    task = load_task(sys.argv[1] if len(sys.argv) > 1 else "insertion_sort")
    model = OpenAICompatible.from_env()
    log_path = LOG_DIR / f"prover_{task.task_id}_{model.model.replace('/', '_')}_{int(time.time())}.jsonl"
    result = prove(task, model, log_path=log_path)
    print(f"\n{'solved' if result.solved else 'not solved'} in {len(result.attempts)} attempt(s)")
    print(f"log: {log_path}")
    if result.solved:
        print("\n" + result.solution)
    sys.exit(0 if result.solved else 1)


if __name__ == "__main__":
    main()
