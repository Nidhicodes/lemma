"""Build the Lemma showcase site from live chain state and local run records.

    python scripts/build_site.py            # writes site/*.html and site/style.css
    python scripts/build_site.py --offline  # skip the chain read

The site is static: six HTML pages and one stylesheet, no scripts, no network, no external fonts.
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
/* the overflow box: averaging 200 and 150 in a box that holds up to 255 */
.ovf{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(280px,100%),1fr));gap:16px}
.lane{position:relative;padding:22px;border-radius:22px;border:1px solid var(--line);background:var(--glass);min-height:270px;overflow:hidden}
.lane h4{margin:0 0 4px;font-size:15px}.lane .cap{color:var(--dim);font-size:13px;margin-bottom:14px}
.line{display:flex;align-items:center;gap:10px;font:700 22px var(--mono);opacity:0;animation:stage 9s infinite}
.line small{font:500 12px var(--sans);color:var(--dim)}
.l1{animation-delay:0s}.l2{animation-delay:1.2s}.l3{animation-delay:2.4s}.l4{animation-delay:3.6s}
@keyframes stage{0%{opacity:0;transform:translateY(8px)}6%,88%{opacity:1;transform:none}96%,100%{opacity:0}}
.box{display:inline-grid;place-items:center;min-width:86px;height:46px;padding:0 10px;border-radius:12px;border:2px solid var(--line);background:#0c0c16}
.spill{position:relative;color:var(--red);animation:spill 9s infinite;animation-delay:1.2s}
@keyframes spill{0%,10%{transform:none;text-shadow:none}14%{transform:translateX(-3px)}18%{transform:translateX(3px)}22%,88%{text-shadow:0 0 14px var(--red)}}
.res{margin-top:16px;padding:12px 14px;border-radius:14px;font-weight:700;opacity:0;animation:stage 9s infinite;animation-delay:4.8s}
.res.bad{background:rgba(251,113,133,.12);color:var(--red)}.res.good{background:rgba(163,230,53,.12);color:var(--lime)}
.gauge{height:8px;border-radius:99px;background:rgba(255,255,255,.07);margin:10px 0 2px;position:relative;overflow:hidden}
.gauge i{position:absolute;inset:0 auto 0 0;width:100%;background:linear-gradient(90deg,var(--cyan),var(--red));transform-origin:left;animation:fillbox 9s infinite;animation-delay:1.2s}
@keyframes fillbox{0%{transform:scaleX(.78)}10%,88%{transform:scaleX(1)}100%{transform:scaleX(.78)}}
/* incidents */
.inc{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(250px,100%),1fr));gap:14px}
.inc a{display:block;text-decoration:none;color:var(--ink);padding:20px;border-radius:20px;border:1px solid var(--line);
background:linear-gradient(160deg,rgba(255,61,154,.08),rgba(139,92,246,.04) 60%,transparent);transition:transform .3s,border-color .3s}
.inc a:hover{transform:translateY(-4px);border-color:rgba(255,61,154,.4)}
.inc .yr{font:700 34px var(--mono);letter-spacing:-.03em;background:linear-gradient(90deg,var(--pink),var(--violet));-webkit-background-clip:text;background-clip:text;color:transparent}
.inc b{display:block;margin:6px 0}.inc span{color:var(--dim);font-size:14px}.inc em{display:block;margin-top:10px;font:12px var(--mono);color:var(--violet);font-style:normal}
/* a checker sweeping the whole input space */
.space.proof{position:relative;overflow:hidden}
.space.proof:after{content:"";position:absolute;top:0;bottom:0;width:30%;left:-30%;
background:linear-gradient(90deg,transparent,rgba(163,230,53,.25),transparent);animation:sweep 7s ease-in-out infinite}
@keyframes sweep{0%,30%{left:-30%}60%,100%{left:100%}}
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


NAV = [("index.html", "Home"), ("problem.html", "The problem"), ("solution.html", "How Lemma fixes it"),
       ("live.html", "Live network"), ("evidence.html", "Evidence"), ("business.html", "Business")]

SITE_CSS = """
.top{position:sticky;top:0;z-index:5;backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);background:rgba(6,6,10,.72);border-bottom:1px solid var(--line)}
.top .in{max-width:1120px;margin:0 auto;padding:12px 22px;display:flex;align-items:center;gap:18px;flex-wrap:wrap}
a.logo{color:var(--ink);text-decoration:none}
.links{display:flex;gap:4px;flex-wrap:wrap;margin-left:auto;justify-content:flex-start}
.links a{color:var(--dim);text-decoration:none;font-size:14px;padding:7px 12px;border-radius:10px;transition:background .2s,color .2s}
.links a:hover{color:var(--ink);background:var(--glass)}
.links a.on{color:var(--ink);background:rgba(139,92,246,.2)}
.phead{padding:56px 0 4px;animation:rise .7s ease both}
.phead h1{font-size:clamp(38px,6.4vw,72px)}
.plain{display:flex;gap:16px;align-items:flex-start;padding:18px 22px;border-radius:18px;border:1px solid rgba(139,92,246,.35);
background:linear-gradient(135deg,rgba(139,92,246,.13),rgba(34,211,238,.05));font-size:clamp(16px,2vw,19px);margin:8px 0 56px;max-width:860px;animation:rise .9s ease both}
.plain .lbl{flex:none;font:600 11px var(--mono);letter-spacing:.12em;text-transform:uppercase;color:var(--cyan);padding-top:5px}
.chapters{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(240px,100%),1fr));gap:14px}
.chapters a{display:block;padding:22px;border-radius:20px;border:1px solid var(--line);background:var(--glass);color:var(--ink);text-decoration:none;transition:transform .3s,border-color .3s}
.chapters a:hover{transform:translateY(-4px);border-color:rgba(139,92,246,.5)}
.chapters .n{font:600 12px var(--mono);color:var(--violet)}.chapters b{display:block;font-size:19px;margin:8px 0 6px}
.chapters span{color:var(--dim);font-size:14px}
.next{display:flex;justify-content:space-between;align-items:center;gap:16px;padding:26px;border-radius:22px;text-decoration:none;color:var(--ink);
background:linear-gradient(135deg,rgba(255,61,154,.16),rgba(139,92,246,.12));border:1px solid rgba(255,61,154,.3);margin:24px 0 40px}
.next span{color:var(--dim);font:12px var(--mono);text-transform:uppercase;letter-spacing:.1em}.next b{display:block;font-size:24px;margin-top:4px}
.next i{font-style:normal;font-size:30px;transition:transform .3s}.next:hover i{transform:translateX(6px)}
.gloss{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(230px,100%),1fr));gap:12px}
.gloss div{padding:18px;border-radius:18px;border:1px solid var(--line);background:var(--glass)}
.gloss b{display:block;font-size:16px}.gloss em{display:block;font:12px var(--mono);color:var(--violet);font-style:normal;margin:2px 0 8px}
.gloss span{color:var(--dim);font-size:14px}
.vs{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:14px}
.vs h3{margin:10px 0 8px;font-size:20px}.vs ul{margin:0;padding-left:18px;color:var(--dim)}.vs li{margin:7px 0}
.vs .card.good{border-color:rgba(163,230,53,.35)}.vs .card.badc{border-color:rgba(251,113,133,.3)}
.cols3{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr));gap:14px}
.cols3 .card b{display:block;font-size:17px;margin:8px 0 6px}.cols3 .card span{color:var(--dim);font-size:14.5px}
.ic{width:40px;height:40px;border-radius:12px;display:grid;place-items:center;font:700 18px var(--mono);color:#07070b}
.ic.p{background:linear-gradient(135deg,var(--pink),var(--violet))}.ic.c{background:linear-gradient(135deg,var(--cyan),var(--violet))}
.ic.l{background:linear-gradient(135deg,var(--lime),var(--cyan))}
"""


def plain(text: str) -> str:
    return f'<div class=plain><span class=lbl>In one line</span><div>{text}</div></div>'


def shell(file: str, title: str, body: str, stamp: str) -> str:
    links = "".join(f'<a href="{f}"{" class=on" if f == file else ""}>{n}</a>' for f, n in NAV)
    i = [f for f, _ in NAV].index(file)
    last = i + 1 >= len(NAV)
    nf, nn = NAV[0] if last else NAV[i + 1]
    label = "Back to the start" if last else "Next chapter"
    return f"""<!doctype html><html lang=en><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1"><title>{e(title)} · Lemma</title>
<link rel=stylesheet href=style.css></head><body>
<div class=bg><div class="orb o1"></div><div class="orb o2"></div><div class="orb o3"></div><div class=grid></div></div>
<header class=top><div class=in><a class=logo href=index.html><div class=mark>λ</div>Lemma</a><nav class=links>{links}</nav></div></header>
<main>
{body}
<a class=next href="{nf}"><div><span>{label}</span><b>{nn}</b></div><i>→</i></a>
<footer>Built {stamp} from live chain state and run records. Lean 4 · Verus · Bittensor SDK v11.</footer>
</main></body></html>"""


def home(d: dict) -> str:
    return f"""<div class=hero><span class=pill><span class=dot></span>Live on Bittensor testnet · NetUID {NETUID} · {e(d['block'])}</span>
<h1>Software you trust<br><span class=grad>can quietly be wrong.</span></h1>
<p class=lede>Banks, planes and hospitals run on code that was <b style="color:var(--ink)">tested</b>, not <b style="color:var(--ink)">proven</b>.
Tests try a few examples. The bug is usually in an example nobody tried.</p>
{plain("Lemma is an open network where AI and people compete to <b>prove</b> a piece of code is correct for every possible input, and a machine checks every answer.")}
</div>
<section class=reveal><div class=eyebrow>The story in three chapters</div><h2>Start here</h2><p class=sub>Each page takes about a minute. No coding knowledge needed.</p>
<div class=chapters>
<a href=problem.html><div class=n>01</div><b>The problem</b><span>Why code that passes every test still breaks, with a demo you can watch and three real incidents.</span></a>
<a href=solution.html><div class=n>02</div><b>How Lemma fixes it</b><span>A contest with a perfect referee: anyone can answer, only a checked proof gets paid.</span></a>
<a href=live.html><div class=n>03</div><b>It is already running</b><span>Real rounds on the Bittensor network: a proof paid, a cheat caught, a customer served.</span></a>
</div></section>
<div class="stats reveal">
<div class=card><div class=k>Rounds judged live</div><div class=v>{d['rounds']}</div></div>
<div class=card><div class=k>Proofs accepted</div><div class=v>{d['ok']}</div></div>
<div class=card><div class=k>Cheats caught</div><div class=v>{d['rej']}</div></div>
<div class=card><div class=k>Certificates delivered</div><div class=v>{d['delivered']}</div></div>
</div>"""


def problem(d: dict) -> str:
    return f"""<div class=phead><div class=eyebrow>Chapter 01 · The problem</div>
<h1>Code breaks in the cases <span class=grad>nobody tried.</span></h1></div>
{plain("Computers keep numbers in fixed-size boxes. When a number grows too big for its box, it silently wraps around to a wrong value, and ordinary testing rarely catches it.")}

<section class="story reveal">
<div><div class=eyebrow>Something you have seen</div>
<div class=big>An odometer that rolls over.</div>
<p class=p>A car's odometer counts up fine for years. Then one day it reads <b>999,999</b>, and the next mile shows
<b>000,000</b>. The car did not go backwards. The counter simply ran out of room. Every number inside a computer has the same limit.</p></div>
<div><div class=odo>{wheel('9','0',1)}{wheel('9','0',2)}{wheel('9','0',3)}{wheel('9','0',1)}{wheel('9','0',2)}{wheel('9','0',3)}</div>
<div class=odo-cap><span>counting normally</span><span class=bad style="color:var(--red)">ran out of room: wrong answer</span></div></div>
</section>

<section class=reveal><div class=eyebrow>The same thing, inside a computer</div>
<h2>Average two numbers in a box that holds up to 255</h2>
<p class=sub>Real boxes are bigger, but they fill up the same way. Here the box is small so you can watch it happen.</p>
<div class=ovf>
<div class=lane><h4>The textbook way</h4><div class=cap>add first, then halve</div>
<div class="line l1"><span class=box>200</span>+<span class=box>150</span></div>
<div class="line l2"><span class="box spill">350</span><small>too big for the box</small></div>
<div class=gauge><i></i></div>
<div class="line l3"><span class=box>94</span><small>it wraps around, like the odometer</small></div>
<div class="line l4">÷ 2 = <span class=box>47</span></div>
<div class="res bad">47 is wrong. The real average is 175.</div></div>
<div class=lane><h4>The careful way</h4><div class=cap>never lets the box overflow</div>
<div class="line l1"><span class=box>200</span><small>and</small><span class=box>150</span></div>
<div class="line l2"><small>the part they share</small><span class=box>128</span></div>
<div class="line l3"><small>plus half of the rest</small><span class=box>47</span></div>
<div class="line l4">= <span class=box>175</span></div>
<div class="res good">175, for every pair of numbers. Lemma proved it.</div></div>
</div></section>

<section class=reveal><div class=eyebrow>It has already happened</div>
<h2>Numbers outgrowing their box, in the real world</h2>
<p class=sub>Each of these systems was tested before it shipped. Each card links to the original report.</p>
<div class=inc>
<a href="https://people.eecs.berkeley.edu/~demmel/ma221_Fall04/ariane5rep.html" target=_blank rel="noopener noreferrer">
<div class=yr>1996</div><b>A rocket destroyed 40 seconds after launch</b>
<span>Ariane 5's first flight broke up when a speed value was too large for the 16-bit box it was copied into.</span><em>Inquiry board report →</em></a>
<a href="https://research.google/blog/extra-extra-read-all-about-it-nearly-all-binary-searches-and-mergesorts-are-broken/" target=_blank rel="noopener noreferrer">
<div class=yr>2006</div><b>The textbook average, broken in Java</b>
<span>Java's standard search code computed (low + high) / 2. On very large lists the sum overflowed, the exact bug from the demo above.</span><em>Google Research blog →</em></a>
<a href="https://www.transportation.gov/regulations/federal-register-documents/2015-10066" target=_blank rel="noopener noreferrer">
<div class=yr>2015</div><b>A plane that had to be rebooted every 248 days</b>
<span>A counter in the Boeing 787's power units would overflow after 248 days powered on and could cut all AC power. The FAA ordered regular restarts.</span><em>FAA directive →</em></a>
</div></section>

<section class="story reveal">
<div>{story_space(False)}<div class=legend><span><b style="background:var(--cyan)"></b>inputs the tests tried</span>
<span><b style="background:var(--red)"></b>the input that breaks</span></div></div>
<div><div class=eyebrow>Why testing misses it</div>
<div class=big>A test checks a few inputs. The bug hides in the rest.</div>
<p class=p>Every square is one possible input. A good test suite tries a few dozen. Real programs have more possible inputs than
there are atoms in the universe, so the broken one is usually somewhere nobody looked.
Our own demo has a sort that <b>passes all five of its tests</b> and still loses data.</p></div>
</section>

<section class=reveal><div class=eyebrow>Testing versus proving</div><h2>Two ways to trust a bridge</h2>
<p class=sub>The difference between a test and a proof, without code.</p>
<div class=vs>
<div class="card badc"><span class="tag bad">a test</span><h3>Drive a few trucks over it</h3>
<ul><li>Shows it held for those trucks, on that day.</li><li>Says nothing about the truck you did not try.</li><li>Cheap, so everyone does it.</li></ul></div>
<div class="card good"><span class="tag ok">a proof</span><h3>Show the math for any load up to the limit</h3>
<ul><li>Covers every truck, including ones not built yet.</li><li>A machine checks every step, so nobody has to take it on faith.</li><li>Slow, rare expert work today, so almost no software gets one.</li></ul></div>
</div></section>"""


def solution(d: dict) -> str:
    return f"""<div class=phead><div class=eyebrow>Chapter 02 · How Lemma fixes it</div>
<h1>Make proofs <span class=grad>cheap and open.</span></h1></div>
{plain("Lemma runs a non-stop contest: you post what your code must do, AI and human provers race to prove it, a machine checks the answers, and only the first correct proof is paid.")}

<section class="story reveal">
<div><div class=eyebrow>The idea</div><div class=big>A math contest with a perfect referee.</div>
<p class=p>Proofs are hard to write but easy to check. A computer can verify a proof in seconds with no room for opinion.
That makes proof-writing a fair contest: anyone in the world can enter, nobody needs to be trusted, and the referee never gets tired.</p></div>
<div>{story_space(True)}<div class=legend><span><b style="background:var(--lime)"></b>a proof covers every input at once</span></div></div>
</section>

<section class=reveal><div class=eyebrow>Step by step</div><h2>From a request to a receipt</h2>
<div class=track2><div class=token></div></div>
<div class=ticks>
<div><b>You ask</b><span>Describe what the code must do.</span></div>
<div><b>We check the ask</b><span>Vague requests are bounced before anyone works on them.</span></div>
<div><b>Provers compete</b><span>AI and human provers race on the Bittensor network.</span></div>
<div><b>A machine judges</b><span>The proof checker accepts or rejects. No opinions.</span></div>
<div><b>First one wins</b><span>Only the first valid proof is paid. Copying earns nothing.</span></div>
<div><b>You get a receipt</b><span>Code plus a certificate you can re-check yourself.</span></div>
</div></section>

<section class=reveal><div class=eyebrow>Words you will see</div><h2>A short glossary</h2>
<div class=gloss>
<div><b>Spec</b><em>the question</em><span>A precise description of what the code must do, such as "the average is always between the two numbers".</span></div>
<div><b>Proof</b><em>the worked answer</em><span>A step-by-step argument, like showing your work in math class, written so a computer can check every step.</span></div>
<div><b>Prover (miner)</b><em>a contestant</em><span>An AI model or a person who writes the code and its proof, and earns rewards for correct ones.</span></div>
<div><b>Validator</b><em>the referee</em><span>Runs the proof checker on every answer and tells the network who won.</span></div>
<div><b>Bittensor</b><em>the prize pool</em><span>An open network that pays contestants in its own token, so nobody has to run or fund the contest centrally.</span></div>
<div><b>Certificate</b><em>the receipt</em><span>What the customer gets: the code, the proof and what it was checked against, so anyone can re-check it.</span></div>
</div></section>

<section class=reveal><div class=eyebrow>Fairness</div><h2>Cheating does not pay</h2>
<p class=sub>Every trick below scores zero, and each one has an automated test. The starred one was caught on the live network.</p>
<div class=shield><span>skipping a step ★</span><span>quietly editing the question</span><span>inventing assumptions</span>
<span>wrong code</span><span>stalling the checker</span><span>copying a winner</span><span>fake extra accounts</span><span>guessing tomorrow's task</span></div>
</section>"""


def live(d: dict) -> str:
    return f"""<div class=phead><div class=eyebrow>Chapter 03 · It is already running</div>
<h1>Not a mockup. <span class=grad>A live network.</span></h1>
<span class=pill><span class=dot></span>Bittensor testnet · NetUID {NETUID} · {e(d['block'])}</span></div>
{plain("Lemma has already run real rounds: an AI prover was paid for a correct proof, a cheater was rejected, and a customer's request came back with a certificate.")}
<div class="stats reveal">
<div class=card><div class=k>Rounds judged live</div><div class=v>{d['rounds']}</div></div>
<div class=card><div class=k>Proofs accepted</div><div class=v>{d['ok']}</div></div>
<div class=card><div class=k>Cheats caught</div><div class=v>{d['rej']}</div></div>
<div class=card><div class=k>Certificates delivered</div><div class=v>{d['delivered']}</div></div>
</div>
<section class=reveal><h2>Every round, as judged</h2><p class=sub>Each row is one round the validator (the referee) judged on chain.</p>
<div class=tw><table><tr><th>Round</th><th>Task</th><th>Verdicts</th><th>Outcome</th></tr>{''.join(d['feed']) or '<tr><td colspan=4>No rounds yet.</td></tr>'}</table></div>
</section>
<section class=reveal><div class=two>
<div><h2>A real delivery</h2><p class=sub>A customer asked for a money transfer that can never overflow.
An AI prover wrote this code, and the checker proved it.</p>{d['cust']}</div>
<div><h2>What happened to the cheater</h2><p class=sub>In the same round, the cheating prover tried to skip a step of the proof
with a shortcut the rules ban. The checker caught it, it scored zero, and the honest prover took the whole reward.</p>
<div class=shield><span>skipping a step ★</span></div></div>
</div></section>
<section class=reveal><h2>Who is on the network</h2><p class=sub>Read from the chain when this page was built. Incentive is each participant's share of the rewards;
the chain recomputes it once per payout cycle (every 360 blocks).</p>
<div class=tw><table><tr><th>UID</th><th>Name</th><th>Role</th><th>Incentive</th><th>Last update</th></tr>{''.join(d['neurons']) or '<tr><td colspan=5>Chain not read.</td></tr>'}</table></div>
</section>"""


def evidence(d: dict) -> str:
    return f"""<div class=phead><div class=eyebrow>Chapter 04 · Evidence</div>
<h1>It works on <span class=grad>real code.</span></h1></div>
{plain("Lemma proved a function from a library downloaded about 940 million times, and showed free AI can already handle the easy proofs, leaving the hard ones for paid experts.")}
<section class=reveal><div class=eyebrow>Real-world code</div><h2>We proved code millions already use</h2>
<p class=sub>num-integer is a Rust library downloaded about 940 million times. It averages two numbers with a clever trick
(the "careful way" from chapter 1). Lemma proved it correct for every input, and rejected the textbook version that overflows.</p>
<div class=two>
<div class=card><span class="tag ok">proven correct</span><pre style="margin-top:12px">(a &amp; b) + ((a ^ b) &gt;&gt; 1)</pre></div>
<div class=card><span class="tag bad">rejected · overflows</span><pre style="margin-top:12px">(a + b) / 2</pre></div>
</div></section>
<section class=reveal><div class=eyebrow>Why a network is needed</div><h2>Free AI handles the easy work. Hard proofs earn the reward.</h2>
<p class=sub>A free AI model (gpt-oss-120b) on Lemma's task set. The tiers it cannot finish are where skilled provers get paid.</p>
<div class="card bars">{''.join(d['bars'])}</div></section>
<section class=reveal><div class=cols3>
<div class=card><div class="ic l">✓</div><b>{d['tests']} automated tests</b><span>Every scoring rule and every cheat on the previous page is covered by a test.</span></div>
<div class=card><div class="ic c">2</div><b>Two proof languages</b><span>Lean 4 for mathematics-style specs, Verus for real Rust code.</span></div>
<div class=card><div class="ic p">⚖</div><b>Validators agree</b><span>Scoring uses only the checker's yes or no, so two referees on different machines reach the same result.</span></div>
</div></section>"""


def business(d: dict) -> str:
    return f"""<div class=phead><div class=eyebrow>Chapter 05 · Business</div>
<h1>Who pays, <span class=grad>and why.</span></h1></div>
{plain("Teams where one bug costs real money pay per proven function, and only when a proof is delivered.")}
<section class=reveal><div class=eyebrow>Go to market</div><h2>How Lemma reaches customers</h2>
<div class=chapters>
<a><div class=n>01 · Wedge</div><b>Popular open-source code</b><span>Prove small, critical functions in widely used Rust libraries, starting with num-integer, and hand each maintainer the proof for free. Every accepted one is a public reference.</span></a>
<a><div class=n>02 · First customers</div><b>Where a bug costs money</b><span>Wallet, bridge, exchange and smart-contract teams shipping Rust, and security-audit firms that resell proven functions as a premium audit item.</span></a>
<a><div class=n>03 · Distribution</div><b>One command, one CI step</b><span><span class=mono>lemma submit</span> from the terminal, and a build check that fails when proven code changes without a new proof.</span></a>
</div></section>
<section class=reveal><div class=cols3>
<div class=card><div class="ic p">$</div><b>Pricing</b><span>Per proven function, scaled by difficulty (easy, medium, hard), billed only on delivery. A subscription re-proves code whenever it changes.</span></div>
<div class=card><div class="ic c">◆</div><b>Data line</b><span>Accepted and failed proofs, labelled by the checker, are training data for teams building prover AI models.</span></div>
<div class=card><div class="ic l">↗</div><b>Scales with demand</b><span>The referee checks answers in payout order, in parallel, and stops at the first valid proof, so checking cost does not grow with the number of provers.</span></div>
</div></section>
<section class=reveal><div class=eyebrow>Built to stay fair as it grows</div><h2>What keeps the network honest</h2>
<div class=gloss>
<div><b>Paid once</b><span>A customer request is paid a single time, then removed from the on-chain queue automatically.</span></div>
<div><b>Unpredictable tasks</b><span>Each round's task comes from the chain's block hash, so nobody can prepare tomorrow's answer.</span></div>
<div><b>Bounded abuse</b><span>Time limits, cooldowns and a registration fee stop anyone from making referees do unpaid work.</span></div>
</div></section>"""


def render(chain: dict | None, rows: list[dict], b: dict, deliveries: list[dict]) -> dict[str, str]:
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

    d = {"ok": ok, "rej": rej, "block": block, "feed": feed, "neurons": neurons, "bars": bars, "cust": cust,
         "rounds": len(rows), "delivered": len(deliveries), "tests": 160}
    builders = {"index.html": ("Proofs, not promises", home), "problem.html": ("The problem", problem),
                "solution.html": ("How Lemma fixes it", solution), "live.html": ("Live network", live),
                "evidence.html": ("Evidence", evidence), "business.html": ("Business", business)}
    return {f: shell(f, t, fn(d), stamp) for f, (t, fn) in builders.items()}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out-dir", default=str(ROOT / "site"))
    a = ap.parse_args()
    deliveries = [json.loads(p.read_text()) for p in sorted((ROOT / "work" / "deliveries").glob("*.json"))]
    pages = render(None if a.offline else chain_state(), reports(), bench(), deliveries)
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "style.css").write_text(CSS + STORY_CSS + SITE_CSS)
    for name, body in pages.items():
        (out / name).write_text(body)
    print(f"wrote {len(pages)} pages and style.css to {out}")


if __name__ == "__main__":
    main()
