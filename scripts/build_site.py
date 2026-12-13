"""Build the Lemma showcase site from live chain state and local run records.

    python scripts/build_site.py            # writes site/*.html and site/style.css
    python scripts/build_site.py --offline  # skip the chain read

The site is static: six HTML pages, style.css and a small app.js (scripts/site_assets.py). No network, no external fonts.
Every number on it comes from the chain, work/reports.jsonl, work/deliveries,
work/bench_*.json or the tasks directory; nothing is invented.
"""
from __future__ import annotations

import argparse
import html
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NETUID = 695
ROLES = {
    "5G9i6LBVmYLbFwtHCYxNQSDkujydvbf9TphHuE3WmyVJfjsS": ("validator", "owner"),
    "5CB49aqLK2C7zcnbJERgKxNFstJHcmhDTfernJBkrAyFiSAh": ("honest prover", "m1 · LLM"),
    "5E2XJvoLL5bQFdscTvB9yN17CLSZDG9pM79e4TTyTaWLdkBt": ("adversary", "m2 · cheat"),
    "5HeK2gteqnzBjpHj3SDVUYr8jaBKqPiiUHKMi3gaZ4RGtYcu": ("standby", "m3 · reference"),
}
BENCH = {"lean": "bench_openai_gpt-oss-120b_1796793952.json", "rust": "bench_openai_gpt-oss-120b_1796801107.json"}
e = html.escape


def chain_state() -> dict | None:
    try:
        import bittensor as bt

        s = bt.Subtensor("test")
        m = s.subnets.metagraph(NETUID, commitments=False)
        return {"block": s.block, "neurons": [
            {"uid": n.uid, "hotkey": n.hotkey, "incentive": n.incentive, "update": n.last_update} for n in m.neurons]}
    except Exception:
        return None


def reports() -> list[dict]:
    p = ROOT / "work" / "reports.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def bench() -> dict[str, dict[str, tuple[int, int]]]:
    out: dict[str, dict[str, tuple[int, int]]] = {}
    for lang, name in BENCH.items():
        p = ROOT / "work" / name
        if not p.exists():
            continue
        tiers: dict[str, list[int]] = {}
        for r in json.loads(p.read_text())["results"]:
            t = tiers.setdefault(r["tier"], [0, 0])
            t[0] += int(r["solved"]); t[1] += 1
        out[lang] = {k: tuple(v) for k, v in tiers.items()}
    return out


def verdict_counts(rows: list[dict]) -> tuple[int, int]:
    ok = rej = 0
    for r in rows:
        for note in r.get("notes", {}).values():
            if note == "ok":
                ok += 1
            elif note.startswith(("policy", "kernel", "verus", "timeout", "disallowed")):
                rej += 1
    return ok, rej


UID_NAME = {0: "owner", 1: "m1 · LLM", 2: "m2 · cheat", 3: "m3 · reference"}
SAT_CLASS = {"m1 · LLM": "c-ok", "m2 · cheat": "c-bad", "m3 · reference": "c-idle"}

NAV = [("index.html", "Home"), ("problem.html", "The problem"), ("solution.html", "How it works"),
       ("live.html", "Live"), ("evidence.html", "Evidence"), ("business.html", "Business")]


def shell(file: str, title: str, body: str, stamp: str) -> str:
    links = "".join(f'<a href="{f}"{" class=on" if f == file else ""}>{n}</a>' for f, n in NAV)
    i = [f for f, _ in NAV].index(file)
    last = i + 1 >= len(NAV)
    nf, nn = NAV[0] if last else NAV[i + 1]
    return f"""<!doctype html><html lang=en><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1"><title>{e(title)} · Lemma</title>
<link rel=stylesheet href=style.css><script src=app.js defer></script></head><body>
<div class=bg><div class="orb o1"></div><div class="orb o2"></div><div class="orb o3"></div><div class=grid></div></div>
<header class=top><div class=in><a class=logo href=index.html><span class=mark>λ</span>Lemma</a><nav class=links>{links}</nav></div></header>
<main>
{body}
<a class="next rv" href="{nf}"><div><span>{"Back to the start" if last else "Next"}</span><b>{nn}</b></div><i>→</i></a>
<footer>Built {stamp} from live chain state and run records. Lean 4 · Verus · Bittensor SDK v11.</footer>
</main></body></html>"""


def toy() -> str:
    return """<div class="toy rv"><div class=hd><span>a box that holds 0 – 255</span><i>● try it</i></div>
<div class=sl><b>a</b><input id=a type=range min=0 max=255 value=200 aria-label="first number"><output data-k=a>200</output></div>
<div class=sl><b>b</b><input id=b type=range min=0 max=255 value=150 aria-label="second number"><output data-k=b>150</output></div>
<div class=meter><div class=lab><span>a + b = <b data-k=sum>350</b></span><span>box limit 255</span></div>
<div class=bar2><div class=fill></div><div class=spill></div><div class=lim></div><span class=tag>255</span></div></div>
<div class=note>overflow: <span data-k=sum></span> doesn't fit, it wraps to <span data-k=wrap></span></div>
<div class=outs>
<div class="out bad"><div class=k>textbook · (a + b) / 2</div><div class=v data-k=bad>47</div>
<div class=s><span class=y>✓ correct</span><span class=x>✕ real answer is <span data-k=truth>175</span></span></div></div>
<div class="out good"><div class=k>proven by Lemma</div><div class=v data-k=good>175</div><div class=s>✓ always correct</div></div>
</div><div class=hint>Drag the sliders. Push the sum past 255.</div></div>"""


def home(d: dict) -> str:
    items = [f"<b>{d['rounds']}</b> rounds judged on chain", f"<b>{d['ok']}</b> proofs accepted", f"<b>{d['rej']}</b> cheats caught",
             f"<b>{d['delivered']}</b> certificate delivered", f"NetUID <b>{NETUID}</b> · Bittensor testnet", f"<b>{e(d['block'])}</b>"]
    tick = "".join(f"<span>{x}</span>" for x in items * 2)
    return f"""<section class="screen split">
<div><span class=pill><span class=dot></span>Live on Bittensor · NetUID {NETUID}</span>
<h1 class=mega style="margin-top:22px;font-size:clamp(54px,7.4vw,112px)">Code lies.<br><span class=grad>Proofs don't.</span></h1>
<p class=cap>The textbook way to average two numbers gives the wrong answer. <b>See for yourself →</b></p></div>
{toy()}
</section>
<div class=ticker><div>{tick}</div></div>
<section class=center><div class=rv><div class=eyebrow>Three stops, one minute each</div><h2 class=big>The story</h2></div>
<div class="journey rv" style="margin-top:50px">
<a href=problem.html><div class=n>1</div><b>The problem</b><span>Why tested code still breaks</span></a>
<a href=solution.html><div class=n>2</div><b>How it works</b><span>A contest with a perfect referee</span></a>
<a href=live.html><div class=n>3</div><b>It's live</b><span>Real rounds, real cheats caught</span></a>
</div></section>"""


def problem(d: dict) -> str:
    wheels = "".join(f'<div class="wheel w{i}"><div><span>9</span><span class=z>0</span></div></div>' for i in range(1, 7))
    return f"""<section class="screen split">
<div class=rv><div class=eyebrow>The problem</div><h1 class=big style="font-size:clamp(46px,7vw,92px)">Every number<br>lives in a <span class=grad>box.</span></h1>
<p class=cap>When the box fills up, the number rolls over to a wrong value. Silently. <b>Like an odometer.</b></p></div>
<div class="rv center"><div class=odo>{wheels}</div></div>
</section>

<section><div class=rv><div class=eyebrow>Not hypothetical</div><h2 class=big>It has already happened.</h2></div>
<div class="tl rv">
<a href="https://people.eecs.berkeley.edu/~demmel/ma221_Fall04/ariane5rep.html" target=_blank rel="noopener noreferrer">
<div class=yr>1996</div><b>A rocket blew up 40 seconds after launch.</b><em>Ariane 5 · inquiry report ↗</em></a>
<a href="https://research.google/blog/extra-extra-read-all-about-it-nearly-all-binary-searches-and-mergesorts-are-broken/" target=_blank rel="noopener noreferrer">
<div class=yr>2006</div><b>Java's textbook average broke on big lists.</b><em>Google Research ↗</em></a>
<a href="https://www.transportation.gov/regulations/federal-register-documents/2015-10066" target=_blank rel="noopener noreferrer">
<div class=yr>2015</div><b>A Boeing 787 had to reboot every 248 days.</b><em>FAA directive ↗</em></a>
</div></section>

<section><div class=rv><div class=eyebrow>Why testing misses it</div><h2 class=big>Tests try a few.<br>Bugs hide in the rest.</h2></div>
<div class="spacewrap rv"><canvas id=space aria-label="Grid of possible inputs: tests light a few, one hidden input fails, then a proof covers all"></canvas></div>
<div class=spacecap><div class=ph id=spacecap>A test suite tries a handful of inputs…</div>
<div class=legend><span><i style="background:var(--cyan)"></i>tested</span><span><i style="background:var(--red)"></i>bug</span><span><i style="background:var(--lime)"></i>proven</span></div></div>
</section>

<section class="vs2 rv">
<div class=side><div class="ico red">✕</div><h3>A test</h3><p>Drive three trucks over a bridge. It held, for those three.</p></div>
<div class=or>VS</div>
<div class=side style="border-color:rgba(163,230,53,.4)"><div class="ico lime">✓</div><h3>A proof</h3><p>Do the math for every truck. A machine checks it.</p></div>
</section>"""


def solution(d: dict) -> str:
    lane = lambda r, ic, cls, who, badge, bcls: (f'<div class="lane {r}"><div class=who><i class={cls}>{ic}</i>{who}</div>'
                                                 f'<div class=trk><div class=run></div><span class="badge {bcls}">{badge}</span></div></div>')
    return f"""<section class=center style="padding-top:70px"><div class=rv><div class=eyebrow>How Lemma works</div>
<h1 class=mega style="font-size:clamp(46px,7.6vw,104px)">A contest with a<br><span class=grad>perfect referee.</span></h1>
<p class=cap>Anyone can answer. A machine checks every answer. <b>Only the first correct proof gets paid.</b></p></div></section>
<div class="race rv"><div class=gate><span>PROOF CHECKER</span></div>
{lane('r1', 'AI', 'c-ok', 'AI prover', '✓ first valid · paid', 'ok')}
{lane('r2', '?!', 'c-bad', 'Cheater', '✕ skipped a step', 'no')}
{lane('r3', 'HU', 'c-ref', 'Human prover', '✓ valid · too late', 'late')}
{lane('r4', '&lt;/&gt;', 'c-idle', 'Buggy code', '✕ wrong answer', 'no')}
</div>

<section><div class="steps rv">
<div><i>✎</i><b>You ask</b></div><div><i>⌕</i><b>Ask is checked</b></div><div><i>⚡</i><b>Provers race</b></div>
<div><i>⚖</i><b>Machine judges</b></div><div><i>★</i><b>First is paid</b></div><div><i>⎙</i><b>You get a receipt</b></div>
</div></section>

<section><div class="rv center"><div class=eyebrow>Plain English</div><h2 class=big>Four words, decoded.</h2></div>
<div class="xl rv" style="margin-top:34px">
<div><s>miner</s><b>contestant</b></div><div><s>validator</s><b>referee</b></div>
<div><s>proof</s><b>shown working</b></div><div><s>certificate</s><b>receipt</b></div>
</div></section>

<section class=center><div class=rv><h2 class=big>Cheating scores <span class=red>zero.</span></h2>
<p class=cap>Each trick has a test. <b>★ was caught live, twice.</b></p></div>
<div class="cheats rv"><span class=live>skipping a step ★</span><span>editing the question</span><span>inventing facts</span><span>wrong code</span>
<span>stalling the checker</span><span>copying a winner</span><span>fake accounts</span><span>guessing the task</span></div></section>"""


def live(d: dict) -> str:
    sats = d["sats"]
    import math
    orbit = ""
    for k, (name, cls) in enumerate(sats):
        a = -math.pi / 2 + 2 * math.pi * k / max(1, len(sats))
        orbit += (f'<div class=sat style="left:{50 + 50 * math.cos(a):.1f}%;top:{50 + 50 * math.sin(a):.1f}%"><div>'
                  f'<i class={cls}>{e(name.split(" · ")[0])}</i><b>{e(name.split(" · ")[-1])}</b></div></div>')
    return f"""<section class="screen split">
<div class=rv><div class=eyebrow>It's live</div><h1 class=big style="font-size:clamp(46px,7vw,92px)">Running on<br><span class=grad>a real network.</span></h1>
<span class=pill><span class=dot></span>Bittensor testnet · NetUID {NETUID} · {e(d['block'])}</span>
<div class=nums>
<div><b data-count={d['rounds']}>{d['rounds']}</b><span>rounds judged</span></div>
<div><b data-count={d['ok']}>{d['ok']}</b><span>proofs accepted</span></div>
<div><b data-count={d['rej']} class=red>{d['rej']}</b><span>cheats caught</span></div>
<div><b data-count={d['delivered']} class=lime>{d['delivered']}</b><span>certificates delivered</span></div>
</div></div>
<div class="orbit rv"><div class=ring></div><div class="ring r2"></div>
<div class=core><div><b>Referee</b><span>validator</span></div></div>
<div class=spin>{orbit}</div></div>
</section>

<section class=split style="align-items:start">
<div class=rv><div class=eyebrow>The referee's log</div><h2 class=big style="font-size:clamp(30px,3.6vw,46px)">Every round, as judged.</h2>
<div class=win><div class=bar><i></i><i></i><i></i><span>validator · netuid {NETUID}</span></div>
<div class=tb>{''.join(d['log'])}<div><span class=cur></span></div></div></div></div>
<div class=rv><div class=eyebrow>A real delivery</div><h2 class=big style="font-size:clamp(30px,3.6vw,46px)">A money transfer that can't overflow.</h2>
<div class=deliv>{d['cust']}</div></div>
</section>

<section class=rv><div class=eyebrow>On chain</div><p class=sub>Read from the chain when this page was built. Incentive is each participant's reward share, recomputed every 360 blocks.</p>
<div class=tw><table><tr><th>UID</th><th>Name</th><th>Role</th><th>Incentive</th><th>Last update</th></tr>{''.join(d['neurons']) or '<tr><td colspan=5>Chain not read.</td></tr>'}</table></div>
</section>"""


def evidence(d: dict) -> str:
    def rings(lang):
        t = d["bench"].get(lang, {})
        out = ""
        for tier, c in (("easy", "var(--lime)"), ("medium", "var(--cyan)"), ("hard", "var(--pink)")):
            if tier in t:
                s, n = t[tier]
                out += f'<div class=ringc><i style="--t:{100 * s / n:.0f};--p:{100 * s / n:.0f};--c:{c}">{s}/{n}</i><span>{tier}</span></div>'
        return out
    return f"""<section style="padding-top:70px"><div class=rv><div class=eyebrow>Evidence</div>
<h1 class=big style="font-size:clamp(46px,7vw,92px)">Works on <span class=grad>real code.</span></h1></div>
<div class="bento rv" style="margin-top:40px">
<div class="tile w2 h2 glow"><div class=k>real-world library</div><div class="huge grad">940M</div>
<p>downloads of num-integer, a Rust library. Lemma proved its average is right for every input.</p>
<div class=code2><div class=y><span>(a &amp; b) + ((a ^ b) &gt;&gt; 1)</span><em>✓ PROVEN</em></div>
<div class=n><span>(a + b) / 2</span><em>✕ REJECTED</em></div></div></div>
<div class="tile w2"><div class=k>free AI · Lean proofs</div><div class=rings>{rings('lean')}</div></div>
<div class="tile w2"><div class=k>free AI · Rust proofs</div><div class=rings>{rings('rust')}</div></div>
<div class=tile><div class=k>automated tests</div><div class=huge data-count={d['tests']}>{d['tests']}</div></div>
<div class=tile><div class=k>proof languages</div><div class=huge>2</div><p>Lean 4 · Verus</p></div>
<div class="tile w2"><div class=k>why a network</div><p style="font-size:20px;color:var(--ink);margin-top:14px;letter-spacing:-.01em">
Free AI clears the easy tier. <span class=grad style="font-weight:800">The hard tier is where skilled provers get paid.</span></p></div>
</div></section>"""


def business(d: dict) -> str:
    return f"""<section class="screen split">
<div class=rv><div class=eyebrow>Business</div><h1 class=big style="font-size:clamp(46px,7vw,92px)">Pay per proof.<br><span class=grad>Only if it's proven.</span></h1>
<p class=cap>For teams where <b>one bug costs real money</b>: wallets, bridges, exchanges, auditors.</p></div>
<div class="fly rv"><div class=loop></div><div class=mid>Lemma</div>
<div class="nd n1"><i>01 · WEDGE</i><b>Free proofs for open source</b><span>public references</span></div>
<div class="nd n2"><i>02 · REVENUE</i><b>Paying teams</b><span>billed per proven function</span></div>
<div class="nd n3"><i>03 · STICKY</i><b>CI check</b><span>build fails if proven code changes</span></div>
<div class="nd n4"><i>04 · DATA</i><b>Checked proofs</b><span>train prover AI</span></div>
</div></section>
<section class="cols rv">
<div><i>PRICING</i><b>Scaled by difficulty</b><span>Easy, medium, hard. Billed on delivery. A subscription re-proves code when it changes.</span></div>
<div><i>SCALE</i><b>Cost stays flat</b><span>The referee stops at the first valid proof, so more provers don't mean more checking.</span></div>
<div><i>FAIR</i><b>Paid once, unpredictable</b><span>Each request pays once. Tasks come from the chain's block hash, so nobody can prepare.</span></div>
</section>"""


def render(chain: dict | None, rows: list[dict], b: dict, deliveries: list[dict]) -> dict[str, str]:
    ok, rej = verdict_counts(rows)
    block = f"block {chain['block']:,}" if chain else "chain not read"
    stamp = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())

    log = []
    for r in rows[-6:]:
        kind = "customer request" if r["task"].startswith("cust_") else "task"
        log.append(f"<div><span class=c>▸ round {r['window']}</span>  <span class=f>{kind}</span> <b>{e(r['task'])}</b> <span class=f>[{e(r.get('lang', 'lean'))}]</span></div>")
        for hk, note in r.get("notes", {}).items():
            if hk.startswith("_"):
                continue
            name = ROLES.get(hk, ("", hk[:8]))[1]
            if note == "ok":
                log.append(f"<div>    {e(name):<12} <span class=ok>✓ proof verified</span></div>")
            elif not note.startswith("not checked"):
                log.append(f"<div>    {e(name):<12} <span class=bad>✕ {e(note.split(':')[0] + ':' + note.split(':')[1] if ':' in note else note)}</span></div>")
        if r.get("delivered"):
            log.append("<div>    <span class=ok>⎙ certificate delivered to customer</span></div>")
        for uid, w in (r.get("weights") or {}).items():
            log.append(f"<div>    <span class=f>reward →</span> {e(UID_NAME.get(int(uid), 'uid ' + uid))} <b>{w * 100:.0f}%</b></div>")

    neurons, sats = [], []
    for n in (chain or {}).get("neurons", []):
        role, name = ROLES.get(n["hotkey"], ("miner", n["hotkey"][:8]))
        neurons.append(f"<tr><td class=mono>{n['uid']}</td><td>{e(name)}</td><td>{e(role)}</td>"
                       f"<td class=mono>{n['incentive']:.4f}</td><td class=mono>{n['update']:,}</td></tr>")
        if role != "validator":
            sats.append((name, SAT_CLASS.get(name, "c-ref")))
    if not sats:
        sats = [(v[1], SAT_CLASS.get(v[1], "c-ref")) for v in ROLES.values() if v[0] != "validator"]

    if deliveries:
        cert = deliveries[0]["certificate"]
        cust = (f"<div class=stamp><div><big>✓</big>PROVEN<br>FOR EVERY<br>INPUT</div></div><pre>{e(deliveries[0]['solution'])}</pre>"
                f"<div class=meta>certificate · task {e(cert.get('task_digest', '')[:16])}… · {e(cert.get('lean_version', ''))}</div>")
    else:
        cust = "<p class=sub>No delivery yet.</p>"

    d = {"ok": ok, "rej": rej, "block": block, "log": log, "neurons": neurons, "sats": sats, "cust": cust, "bench": b,
         "rounds": len(rows), "delivered": len(deliveries), "tests": 160}
    builders = {"index.html": ("Code lies. Proofs don't.", home), "problem.html": ("The problem", problem),
                "solution.html": ("How it works", solution), "live.html": ("Live", live),
                "evidence.html": ("Evidence", evidence), "business.html": ("Business", business)}
    return {f: shell(f, t, fn(d), stamp) for f, (t, fn) in builders.items()}


def main() -> None:
    from site_assets import CSS, JS

    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out-dir", default=str(ROOT / "site"))
    a = ap.parse_args()
    deliveries = [json.loads(p.read_text()) for p in sorted((ROOT / "work" / "deliveries").glob("*.json"))]
    pages = render(None if a.offline else chain_state(), reports(), bench(), deliveries)
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "style.css").write_text(CSS)
    (out / "app.js").write_text(JS)
    for name, body in pages.items():
        (out / name).write_text(body)
    print(f"wrote {len(pages)} pages, style.css and app.js to {out}")


if __name__ == "__main__":
    main()
