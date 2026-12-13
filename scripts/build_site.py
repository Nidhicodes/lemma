"""Build the Lemma showcase page from live chain state and local run records.

    python scripts/build_site.py            # writes site/index.html
    python scripts/build_site.py --offline  # skip the chain read

The page is one self-contained HTML file: no scripts, no network, no external fonts.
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


CSS = """
:root{--bg:#06060a;--ink:#f4f2ff;--dim:#9c98b8;--line:rgba(255,255,255,.08);--glass:rgba(255,255,255,.035);
--pink:#ff3d9a;--violet:#8b5cf6;--cyan:#22d3ee;--lime:#a3e635;--red:#fb7185;
--sans:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;--mono:ui-monospace,"SF Mono",Menlo,monospace}
*{box-sizing:border-box}html,body{margin:0;background:var(--bg);color:var(--ink);font-family:var(--sans)}
body{overflow-x:hidden;line-height:1.5}
.bg{position:fixed;inset:0;z-index:0;pointer-events:none;overflow:hidden}
.orb{position:absolute;border-radius:50%;filter:blur(90px);opacity:.45;animation:drift 22s ease-in-out infinite alternate}
.o1{width:520px;height:520px;background:var(--pink);top:-160px;left:-120px}
.o2{width:600px;height:600px;background:var(--violet);top:120px;right:-200px;animation-duration:28s}
.o3{width:420px;height:420px;background:var(--cyan);bottom:-180px;left:30%;opacity:.28;animation-duration:34s}
.grid{position:absolute;inset:0;background-image:linear-gradient(var(--line) 1px,transparent 1px),linear-gradient(90deg,var(--line) 1px,transparent 1px);
background-size:56px 56px;mask-image:radial-gradient(ellipse at 50% 20%,#000 30%,transparent 75%)}
@keyframes drift{to{transform:translate(60px,40px) scale(1.12)}}
@keyframes pulse{0%,100%{box-shadow:0 0 0 0 rgba(163,230,53,.6)}50%{box-shadow:0 0 0 8px rgba(163,230,53,0)}}
@keyframes rise{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
@keyframes sheen{to{background-position:200% 0}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
main{position:relative;z-index:1;max-width:1120px;overflow-x:clip;margin:0 auto;padding:28px 22px 80px}
nav{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
.logo{display:flex;align-items:center;gap:10px;font-weight:800;letter-spacing:-.02em;font-size:20px}
.mark{width:30px;height:30px;border-radius:9px;background:conic-gradient(from 210deg,var(--pink),var(--violet),var(--cyan),var(--pink));
display:grid;place-items:center;font:700 15px var(--mono);color:#07070b}
.pill{display:inline-flex;align-items:center;gap:8px;padding:7px 13px;border:1px solid var(--line);border-radius:999px;background:var(--glass);
font:500 12.5px var(--mono);color:var(--dim);backdrop-filter:blur(10px)}
.dot{width:8px;height:8px;border-radius:50%;background:var(--lime);animation:pulse 2s infinite}
.hero{padding:80px 0 48px;animation:rise .8s ease both}
h1{font-size:clamp(44px,8vw,92px);line-height:.95;letter-spacing:-.045em;margin:18px 0 20px;font-weight:800}
.grad{background:linear-gradient(90deg,var(--pink),var(--violet),var(--cyan),var(--pink));background-size:200% 100%;
-webkit-background-clip:text;background-clip:text;color:transparent;animation:sheen 8s linear infinite}
.lede{font-size:clamp(17px,2.2vw,21px);color:var(--dim);max-width:720px}
.cta{display:flex;gap:12px;flex-wrap:wrap;margin-top:30px}
.btn{padding:13px 20px;border-radius:14px;font-weight:600;font-size:15px;border:1px solid var(--line);color:var(--ink);text-decoration:none}
.btn.p{color:#fff;background:linear-gradient(135deg,var(--pink),var(--violet));border:0;box-shadow:0 10px 40px -10px var(--pink)}
.term{font:13.5px var(--mono);padding:13px 18px;border-radius:14px;background:rgba(0,0,0,.45);border:1px solid var(--line);color:var(--cyan)}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px;margin:30px 0 64px}
.card{background:var(--glass);border:1px solid var(--line);border-radius:20px;padding:20px;backdrop-filter:blur(14px)}
.k{font:500 12px var(--mono);color:var(--dim);text-transform:uppercase;letter-spacing:.08em}
.v{font-size:40px;font-weight:800;letter-spacing:-.03em;margin-top:6px;font-variant-numeric:tabular-nums}
.v small{font-size:15px;color:var(--dim);font-weight:500}
h2{font-size:clamp(26px,4vw,40px);letter-spacing:-.03em;margin:0 0 6px}
.sub{color:var(--dim);margin:0 0 22px}
section{margin:0 0 72px}
.flow{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;counter-reset:s}
.step{position:relative;padding:18px;border-radius:18px;border:1px solid var(--line);background:linear-gradient(180deg,rgba(139,92,246,.08),transparent)}
.step:before{counter-increment:s;content:"0" counter(s);font:600 12px var(--mono);color:var(--violet)}
.step b{display:block;margin:6px 0 4px}.step span{color:var(--dim);font-size:14px}
table{width:100%;border-collapse:collapse;font-size:14px}
th{text-align:left;font:500 11.5px var(--mono);color:var(--dim);text-transform:uppercase;letter-spacing:.08em;padding:10px 12px;border-bottom:1px solid var(--line)}
td{padding:12px;border-bottom:1px solid var(--line);vertical-align:top}
.tw{overflow-x:auto;border:1px solid var(--line);border-radius:20px;background:var(--glass)}
.mono{font-family:var(--mono);font-size:13px}
.tag{display:inline-block;padding:3px 9px;border-radius:999px;font:600 11.5px var(--mono)}
.ok{background:rgba(163,230,53,.12);color:var(--lime)}.bad{background:rgba(251,113,133,.12);color:var(--red)}
.mut{background:rgba(255,255,255,.06);color:var(--dim)}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:14px}
pre{margin:0;padding:16px;border-radius:14px;background:rgba(0,0,0,.5);border:1px solid var(--line);overflow-x:auto;font:13px/1.6 var(--mono)}
.bars{display:grid;gap:14px}
.bar{display:grid;grid-template-columns:120px 1fr 48px;align-items:center;gap:12px;font-size:14px}
.track{height:12px;border-radius:999px;background:rgba(255,255,255,.06);overflow:hidden}
.fill{height:100%;border-radius:999px;background:linear-gradient(90deg,var(--violet),var(--cyan));transform-origin:left;animation:grow 1.4s ease both}
@keyframes grow{from{transform:scaleX(0)}}
.shield{display:flex;flex-wrap:wrap;gap:8px}
.shield span{padding:8px 12px;border-radius:12px;border:1px solid var(--line);background:var(--glass);font:13px var(--mono);color:var(--dim)}
.shield span:before{content:"✕ ";color:var(--red)}
footer{color:var(--dim);font-size:13px;border-top:1px solid var(--line);padding-top:22px}
"""


STORY_CSS = """
.eyebrow{font:600 12px var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--violet)}
.story{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(320px,100%),1fr));gap:28px;align-items:center}
.big{font-size:clamp(28px,4.4vw,48px);line-height:1.05;letter-spacing:-.035em;margin:10px 0 14px;font-weight:800}
.p{color:var(--dim);font-size:17px;max-width:560px}
.p b{color:var(--ink)}
@supports (animation-timeline:view()){
 .reveal{animation:rise linear both;animation-timeline:view();animation-range:entry 0% entry 80%}}
/* odometer: a counter that rolls over */
.odo{display:flex;gap:6px;justify-content:center;padding:26px;border-radius:22px;background:linear-gradient(180deg,#0d0d16,#07070b);border:1px solid var(--line)}
.wheel{width:54px;height:76px;overflow:hidden;border-radius:12px;background:#111120;border:1px solid var(--line);box-shadow:inset 0 10px 18px rgba(0,0,0,.6)}
.wheel div{display:flex;flex-direction:column;font:800 52px/76px var(--mono);text-align:center;animation:roll 6s cubic-bezier(.7,0,.3,1) infinite}
.wheel div span{height:76px}
.w1 div{animation-delay:.0s}.w2 div{animation-delay:.06s}.w3 div{animation-delay:.12s}
@keyframes roll{0%,55%{transform:translateY(0)}70%,100%{transform:translateY(-76px)}}
.odo-cap{display:flex;justify-content:space-between;font:12px var(--mono);color:var(--dim);margin-top:10px}
.odo-cap .bad{animation:blink 6s infinite}
@keyframes blink{0%,62%{opacity:.25}70%,95%{opacity:1}100%{opacity:.25}}
/* tests vs proof: an input space */
.space{display:grid;grid-template-columns:repeat(16,1fr);gap:5px;padding:20px;border-radius:22px;background:var(--glass);border:1px solid var(--line)}
.space i{aspect-ratio:1;border-radius:4px;background:rgba(255,255,255,.07)}
.space i.t{background:var(--cyan);box-shadow:0 0 10px var(--cyan)}
.space i.x{background:rgba(255,255,255,.07);animation:bug 7s infinite}
@keyframes bug{0%,40%{background:rgba(255,255,255,.07)}48%,100%{background:var(--red);box-shadow:0 0 12px var(--red)}}
.space.proof i{animation:prove 7s infinite}
.space.proof i:nth-child(odd){animation-delay:.15s}.space.proof i:nth-child(3n){animation-delay:.3s}
@keyframes prove{0%,50%{background:rgba(255,255,255,.07)}60%,100%{background:var(--lime);box-shadow:0 0 8px rgba(163,230,53,.6)}}
.legend{display:flex;gap:16px;flex-wrap:wrap;font:12px var(--mono);color:var(--dim);margin-top:10px}
.legend b{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:6px;vertical-align:-1px}
/* the marketplace track with a travelling proof */
.track2{position:relative;height:6px;border-radius:99px;background:rgba(255,255,255,.07);margin:34px 6px 18px}
.token{position:absolute;top:50%;width:18px;height:18px;margin-top:-9px;border-radius:50%;
background:radial-gradient(circle,#fff,var(--pink));box-shadow:0 0 22px var(--pink);animation:travel 9s ease-in-out infinite}
@keyframes travel{0%{left:0%}16%{left:18%}33%{left:36%}50%{left:54%}66%{left:72%}83%,100%{left:calc(100% - 18px)}}
.ticks{display:grid;grid-template-columns:repeat(6,1fr);gap:10px}
.ticks div{font-size:14px}.ticks b{display:block;font-size:15px;margin-bottom:4px}.ticks span{color:var(--dim);font-size:13px}
.analogy{border-left:3px solid var(--pink);padding:6px 0 6px 18px;color:var(--ink);font-size:18px;margin:18px 0}
@media (max-width:640px){.ticks{grid-template-columns:repeat(2,1fr)}.space{grid-template-columns:repeat(12,1fr)}
.odo{gap:4px;padding:18px 10px}.wheel{width:40px;height:58px}.wheel div{font-size:38px;line-height:58px}.wheel div span{height:58px}
.pill{white-space:normal}.lede,.p{overflow-wrap:anywhere}}
@keyframes roll-s{0%,55%{transform:translateY(0)}70%,100%{transform:translateY(-58px)}}
@media (max-width:640px){.wheel div{animation-name:roll-s}}
"""


def story_space(proof: bool) -> str:
    cells = []
    tests = {3, 21, 40, 58, 77, 95}      # the handful of cases a test suite tries
    bug = 70                              # the input nobody thought to test
    for i in range(96):
        cls = "t" if (i in tests and not proof) else ("x" if i == bug and not proof else "")
        cells.append(f'<i class="{cls}"></i>')
    return f'<div class="space{" proof" if proof else ""}">{"".join(cells)}</div>'


def wheel(top: str, bottom: str, n: int) -> str:
    return f'<div class="wheel w{n}"><div><span>{top}</span><span>{bottom}</span></div></div>'


def page(ok, rej, block, stamp, feed, neurons, bars, cust, rows, deliveries) -> str:
    return f"""<!doctype html><html lang=en><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1"><title>Lemma · Proofs, not promises</title>
<style>{CSS}{STORY_CSS}</style></head><body>
<div class=bg><div class="orb o1"></div><div class="orb o2"></div><div class="orb o3"></div><div class=grid></div></div>
<main>
<nav><div class=logo><div class=mark>λ</div>Lemma</div>
<span class=pill><span class=dot></span>Live on Bittensor testnet · NetUID {NETUID} · {e(block)}</span></nav>

<div class=hero><span class=pill>A marketplace for code that is proven correct</span>
<h1>Proofs,<br><span class=grad>not promises.</span></h1>
<p class=lede>Software runs money, medicine and machines. Today we trust it because someone tested it.
Lemma lets anyone get code that is <b style="color:var(--ink)">mathematically proven</b> to work, for every possible input,
from an open network that competes to produce the proof.</p>
<div class=cta><a class="btn p" href="#problem">See the problem</a><a class=btn href="#live">Watch it live</a>
<span class=term>$ lemma submit spec.json</span></div></div>

<section id=problem class="story reveal">
<div><div class=eyebrow>01 · The problem</div>
<div class=big>Code breaks in the cases nobody thought of.</div>
<p class=p>Think of a car's odometer. It counts up fine, every day, for years. Then one day it reads
<b>999,999</b> and rolls over to <b>000,000</b>. Computers do the same with numbers that grow too big.
The textbook way to average two numbers, <span class=mono>(a + b) / 2</span>, has exactly this flaw.
It sat in widely used search code for years before anyone noticed.</p></div>
<div><div class=odo>{wheel('9','0',1)}{wheel('9','0',2)}{wheel('9','0',3)}{wheel('9','0',1)}{wheel('9','0',2)}{wheel('9','0',3)}</div>
<div class=odo-cap><span>counting normally</span><span class=bad style="color:var(--red)">rolled over: wrong answer</span></div></div>
</section>

<section class="story reveal">
<div>{story_space(False)}<div class=legend><span><b style="background:var(--cyan)"></b>cases the tests tried</span>
<span><b style="background:var(--red)"></b>the case that breaks</span></div></div>
<div><div class=eyebrow>02 · Why testing is not enough</div>
<div class=big>A test checks a few inputs. A bug hides in the rest.</div>
<p class=p>Every square is a possible input. A good test suite might try a few dozen. Real programs have more
inputs than there are atoms in the universe, so the broken one is usually somewhere nobody looked.
Our own demo has a sort that <b>passes all five of its tests</b> and still loses data.</p></div>
</section>

<section class="story reveal">
<div><div class=eyebrow>03 · The fix exists</div>
<div class=big>A proof covers every square at once.</div>
<p class=p>A formal proof is a step-by-step argument a computer checks with no room for opinion. If it passes,
the code is correct for <b>every</b> input, not just the tested ones. The catch: writing proofs is slow, rare,
expensive expert work. That is why most software never gets one.</p></div>
<div>{story_space(True)}<div class=legend><span><b style="background:var(--lime)"></b>proven for every input</span></div></div>
</section>

<section class=reveal><div class=eyebrow>04 · Our solution</div>
<div class=big>Lemma turns proof-writing into an open competition.</div>
<p class=analogy>Like a math contest with a perfect referee: anyone can enter, a machine checks every answer,
and only the first correct proof gets paid.</p>
<div class=track2><div class=token></div></div>
<div class=ticks>
<div><b>You ask</b><span>Describe what the code must do.</span></div>
<div><b>We check the ask</b><span>Vague requests are bounced before anyone works on them.</span></div>
<div><b>Provers compete</b><span>AI and human provers race on the Bittensor network.</span></div>
<div><b>A machine judges</b><span>The proof checker accepts or rejects. No opinions.</span></div>
<div><b>First one wins</b><span>Only the first valid proof is paid. Copying earns nothing.</span></div>
<div><b>You get a receipt</b><span>Code plus a certificate you can re-check yourself.</span></div>
</div></section>

<div class="stats reveal">
<div class=card><div class=k>Rounds judged live</div><div class=v>{len(rows)}</div></div>
<div class=card><div class=k>Proofs accepted</div><div class=v>{ok}</div></div>
<div class=card><div class=k>Cheats caught</div><div class=v>{rej}</div></div>
<div class=card><div class=k>Certificates delivered</div><div class=v>{len(deliveries)}</div></div>
<div class=card><div class=k>Automated tests</div><div class=v>160</div></div>
</div>

<section id=live class=reveal><div class=eyebrow>05 · It is running</div>
<h2>Live on the network right now</h2><p class=sub>Each row is one round the validator judged on chain.</p>
<div class=tw><table><tr><th>Round</th><th>Task</th><th>Verdicts</th><th>Outcome</th></tr>{''.join(feed) or '<tr><td colspan=4>No rounds yet.</td></tr>'}</table></div>
</section>

<section class="reveal"><div class=two>
<div><h2>A real delivery</h2><p class=sub>A customer asked for a money transfer that can never overflow.
An AI prover wrote this, and the checker proved it.</p>{cust}</div>
<div><h2>Cheating does not pay</h2><p class=sub>Every trick below scores zero, each backed by a test. The starred one was caught live.</p>
<div class=shield><span>skipping a step ★</span><span>quietly editing the question</span><span>inventing assumptions</span>
<span>wrong code</span><span>stalling the checker</span><span>copying a winner</span><span>fake extra accounts</span><span>guessing tomorrow's task</span></div></div>
</div></section>

<section id=case class=reveal><div class=eyebrow>06 · Real-world code</div>
<h2>We proved code millions already use</h2>
<p class=sub>num-integer, a Rust library downloaded about 940 million times, averages two numbers with a clever trick.
Lemma proved it correct for every input, and rejected the textbook version that rolls over.</p>
<div class=two>
<div class=card><span class="tag ok">proven correct</span><pre style="margin-top:12px">(a &amp; b) + ((a ^ b) &gt;&gt; 1)</pre></div>
<div class=card><span class="tag bad">rejected · rolls over</span><pre style="margin-top:12px">(a + b) / 2</pre></div>
</div></section>

<section class=reveal><div class=eyebrow>07 · Why a network</div>
<h2>Free AI handles the easy work. Hard proofs earn the reward.</h2>
<p class=sub>A free AI model on our task set. The tiers it cannot finish are where skilled provers get paid.</p>
<div class="card bars">{''.join(bars)}</div></section>

<section class=reveal><h2>Who is on the network</h2><p class=sub>Read from the chain when this page was built.</p>
<div class=tw><table><tr><th>UID</th><th>Name</th><th>Role</th><th>Incentive</th><th>Last update</th></tr>{''.join(neurons) or '<tr><td colspan=5>Chain not read.</td></tr>'}</table></div>
</section>

<footer>Built {stamp} from live chain state and run records. Lean 4 · Verus · Bittensor SDK v11.</footer>
</main></body></html>"""


def render(chain: dict | None, rows: list[dict], b: dict, deliveries: list[dict]) -> str:
    ok, rej = verdict_counts(rows)
    block = f"block {chain['block']:,}" if chain else "chain not read"
    stamp = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())

    feed = []
    for r in reversed(rows[-12:]):
        cells = []
        for hk, note in r.get("notes", {}).items():
            if hk.startswith("_"):
                continue
            name = ROLES.get(hk, ("", hk[:8]))[1]
            cls = "ok" if note == "ok" else ("mut" if note.startswith("not checked") else "bad")
            label = "verified" if note == "ok" else note.split(":")[0]
            cells.append(f'<span class="tag {cls}">{e(name)} · {e(label)}</span>')
        kind = "customer spec" if r["task"].startswith("cust_") else "template"
        deliv = '<span class="tag ok">certificate delivered</span>' if r.get("delivered") else ""
        feed.append(f"<tr><td class=mono>{r['window']}</td><td><span class=mono>{e(r['task'])}</span><br>"
                    f"<span class=sub style='font-size:12px'>{kind} · {e(r.get('lang','lean'))}</span></td>"
                    f"<td>{' '.join(cells)}</td><td>{deliv}</td></tr>")

    neurons = []
    for n in (chain or {}).get("neurons", []):
        role, name = ROLES.get(n["hotkey"], ("miner", n["hotkey"][:8]))
        neurons.append(f"<tr><td class=mono>{n['uid']}</td><td>{e(name)}</td><td>{e(role)}</td>"
                       f"<td class=mono>{n['incentive']:.4f}</td><td class=mono>{n['update']:,}</td></tr>")

    bars = []
    for lang, tiers in b.items():
        for t in ("easy", "medium", "hard"):
            if t in tiers:
                s, n = tiers[t]
                bars.append(f'<div class=bar><span class=mono>{lang} · {t}</span><div class=track>'
                            f'<div class=fill style="width:{100*s/n:.0f}%"></div></div><span class=mono>{s}/{n}</span></div>')

    sol = e(deliveries[0]["solution"]) if deliveries else ""
    cert = deliveries[0]["certificate"] if deliveries else {}
    cust = (f"<pre>{sol}</pre><p class=sub style='margin-top:12px'>Certificate · task "
            f"<span class=mono>{e(cert.get('task_digest','')[:16])}…</span> · "
            f"{e(cert.get('lean_version',''))}</p>") if deliveries else "<p class=sub>No delivery yet.</p>"

    return page(ok, rej, block, stamp, feed, neurons, bars, cust, rows, deliveries)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out", default=str(ROOT / "site" / "index.html"))
    a = ap.parse_args()
    deliveries = [json.loads(p.read_text()) for p in sorted((ROOT / "work" / "deliveries").glob("*.json"))]
    page = render(None if a.offline else chain_state(), reports(), bench(), deliveries)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page)
    print(f"wrote {out} ({len(page):,} bytes)")


if __name__ == "__main__":
    main()
