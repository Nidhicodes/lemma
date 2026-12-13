"""Stylesheet and script for the Lemma showcase site (written to site/style.css and site/app.js)."""

CSS = r"""
:root{--bg:#05050a;--ink:#f5f3ff;--dim:#9a95b8;--faint:#5d5978;--line:rgba(255,255,255,.08);--glass:rgba(255,255,255,.035);
--pink:#ff3d9a;--violet:#8b5cf6;--cyan:#22d3ee;--lime:#a3e635;--red:#fb7185;--amber:#fbbf24;
--sans:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;--mono:ui-monospace,"SF Mono",Menlo,monospace}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font-family:var(--sans);line-height:1.5;overflow-x:hidden;-webkit-font-smoothing:antialiased}
a{color:inherit}
.bg{position:fixed;inset:0;z-index:0;pointer-events:none;overflow:hidden}
.orb{position:absolute;border-radius:50%;filter:blur(100px);opacity:.42;animation:drift 24s ease-in-out infinite alternate}
.o1{width:560px;height:560px;background:var(--pink);top:-200px;left:-160px}
.o2{width:640px;height:640px;background:var(--violet);top:160px;right:-260px;animation-duration:30s}
.o3{width:460px;height:460px;background:var(--cyan);bottom:-220px;left:32%;opacity:.22;animation-duration:36s}
.grid{position:absolute;inset:0;background-image:radial-gradient(rgba(255,255,255,.09) 1px,transparent 1px);background-size:28px 28px;
mask-image:radial-gradient(ellipse at 50% 30%,#000 20%,transparent 70%)}
@keyframes drift{to{transform:translate(70px,50px) scale(1.15)}}
@keyframes sheen{to{background-position:200% 0}}
@keyframes pulse{0%,100%{box-shadow:0 0 0 0 rgba(163,230,53,.6)}50%{box-shadow:0 0 0 8px rgba(163,230,53,0)}}
@keyframes shake{0%,100%{transform:none}25%{transform:translateX(-5px) rotate(-1deg)}75%{transform:translateX(5px) rotate(1deg)}}

/* top bar */
.top{position:sticky;top:0;z-index:20;backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);background:rgba(5,5,10,.66);border-bottom:1px solid var(--line)}
.top .in{max-width:1200px;margin:0 auto;padding:12px 24px;display:flex;align-items:center;gap:20px}
.logo{display:flex;align-items:center;gap:10px;font-weight:800;font-size:19px;letter-spacing:-.02em;text-decoration:none}
.mark{width:30px;height:30px;border-radius:9px;background:conic-gradient(from 210deg,var(--pink),var(--violet),var(--cyan),var(--pink));
display:grid;place-items:center;font:700 15px var(--mono);color:#07070b}
.links{display:flex;gap:2px;margin-left:auto;overflow-x:auto;scrollbar-width:none}
.links a{white-space:nowrap;color:var(--dim);text-decoration:none;font-size:14px;padding:7px 12px;border-radius:10px;transition:.2s}
.links a:hover{color:var(--ink);background:var(--glass)}.links a.on{color:var(--ink);background:rgba(139,92,246,.22)}
.pill{display:inline-flex;align-items:center;gap:8px;padding:7px 13px;border:1px solid var(--line);border-radius:999px;background:var(--glass);
font:500 12.5px var(--mono);color:var(--dim)}
.dot{width:8px;height:8px;border-radius:50%;background:var(--lime);animation:pulse 2s infinite;flex:none}

main{position:relative;z-index:1;max-width:1200px;margin:0 auto;padding:0 24px 60px}
section{padding:90px 0}
.eyebrow{font:600 12px var(--mono);letter-spacing:.16em;text-transform:uppercase;color:var(--violet);margin-bottom:14px}
.mega{font-size:clamp(54px,9.4vw,132px);line-height:.9;letter-spacing:-.055em;font-weight:800;margin:0}
.big{font-size:clamp(34px,5.2vw,66px);line-height:.98;letter-spacing:-.045em;font-weight:800;margin:0 0 16px}
.cap{color:var(--dim);font-size:clamp(16px,1.6vw,19px);max-width:540px;margin:18px 0 0}
.cap b{color:var(--ink)}
.grad{background:linear-gradient(90deg,var(--pink),var(--violet),var(--cyan),var(--pink));background-size:200% 100%;
-webkit-background-clip:text;background-clip:text;color:transparent;animation:sheen 8s linear infinite}
.red{color:var(--red)}.lime{color:var(--lime)}
.mono{font-family:var(--mono)}
.screen{min-height:min(calc(100vh - 60px),920px);display:grid;align-content:center;padding:50px 0}
.split{display:grid;grid-template-columns:1fr 1.05fr;gap:56px;align-items:center}
.center{text-align:center}.center .cap{margin-inline:auto}

/* reveal on scroll */
html.js .rv{opacity:0;transform:translateY(28px);transition:opacity .9s ease,transform .9s cubic-bezier(.2,.7,.2,1)}
html.js .rv.in{opacity:1;transform:none}

/* ===== the break-it toy ===== */
.toy{position:relative;border-radius:30px;padding:28px;background:linear-gradient(160deg,rgba(139,92,246,.16),rgba(8,8,16,.75) 55%);
border:1px solid rgba(139,92,246,.35);box-shadow:0 50px 140px -50px rgba(139,92,246,.75),inset 0 1px 0 rgba(255,255,255,.08)}
.toy .hd{display:flex;justify-content:space-between;align-items:center;font:600 12px var(--mono);color:var(--dim);letter-spacing:.1em;text-transform:uppercase}
.toy .hd i{font-style:normal;color:var(--cyan)}
.sl{display:grid;grid-template-columns:28px 1fr 64px;align-items:center;gap:14px;margin:18px 0}
.sl b{font:700 18px var(--mono);color:var(--dim)}.sl output{font:800 28px var(--mono);text-align:right}
input[type=range]{-webkit-appearance:none;appearance:none;width:100%;height:8px;border-radius:99px;background:rgba(255,255,255,.09);outline:none}
input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;width:26px;height:26px;border-radius:50%;cursor:grab;
background:radial-gradient(circle at 35% 35%,#fff,var(--violet));box-shadow:0 0 0 6px rgba(139,92,246,.25),0 0 24px var(--violet)}
input[type=range]::-moz-range-thumb{width:26px;height:26px;border:0;border-radius:50%;background:var(--violet)}
.meter{margin:22px 0 6px}
.meter .lab{display:flex;justify-content:space-between;font:12px var(--mono);color:var(--dim);margin-bottom:8px}
.bar2{position:relative;height:46px;border-radius:14px;background:rgba(255,255,255,.04);border:1px solid var(--line);overflow:hidden;display:flex}
.bar2 .fill{height:100%;background:linear-gradient(90deg,var(--cyan),var(--violet));transition:width .25s}
.bar2 .spill{height:100%;background:repeating-linear-gradient(-45deg,var(--red) 0 8px,rgba(251,113,133,.55) 8px 16px);transition:width .25s}
.bar2 .lim{position:absolute;left:50%;top:-4px;bottom:-4px;width:2px;background:#fff;box-shadow:0 0 12px #fff}
.bar2 .tag{position:absolute;left:calc(50% + 8px);top:50%;transform:translateY(-50%);font:700 11px var(--mono);color:#fff;opacity:.8}
.note{height:22px;font:600 13px var(--mono);color:var(--red);opacity:0;transition:opacity .3s}
.toy.over .note{opacity:1}
.outs{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:14px}
.out{border-radius:20px;padding:18px;border:1px solid var(--line);background:rgba(0,0,0,.35);transition:.3s}
.out .k{font:600 11px var(--mono);letter-spacing:.1em;text-transform:uppercase;color:var(--dim)}
.out .v{font:800 52px/1.05 var(--mono);letter-spacing:-.04em;margin:6px 0 4px}
.out .s{font:600 13px var(--mono)}
.out.good{border-color:rgba(163,230,53,.4);background:rgba(163,230,53,.06)}.out.good .v,.out.good .s{color:var(--lime)}
.toy.over .out.bad{border-color:rgba(251,113,133,.55);background:rgba(251,113,133,.09);animation:shake .4s}
.toy.over .out.bad .v,.toy.over .out.bad .s{color:var(--red)}
.out.bad .s .x{display:none}.toy.over .out.bad .s .x{display:inline}.toy.over .out.bad .s .y{display:none}
.hint{margin-top:16px;font-size:13px;color:var(--faint);text-align:center}

/* ticker */
.ticker{overflow:hidden;border-block:1px solid var(--line);padding:16px 0;margin:10px 0;
mask-image:linear-gradient(90deg,transparent,#000 12%,#000 88%,transparent)}
.ticker div{display:flex;gap:56px;width:max-content;animation:tick 34s linear infinite;font:600 15px var(--mono);color:var(--dim)}
.ticker b{color:var(--ink)}.ticker span:before{content:"◆ ";color:var(--pink)}
@keyframes tick{to{transform:translateX(-50%)}}

/* chapter journey */
.journey{position:relative;display:grid;grid-template-columns:repeat(3,1fr);gap:20px}
.journey:before{content:"";position:absolute;top:34px;left:8%;right:8%;height:2px;background:linear-gradient(90deg,var(--pink),var(--violet),var(--cyan));opacity:.5}
.journey a{position:relative;text-decoration:none;text-align:center;padding:0 10px}
.journey .n{width:70px;height:70px;margin:0 auto 18px;border-radius:50%;display:grid;place-items:center;font:800 24px var(--mono);
background:#0b0b14;border:2px solid var(--violet);box-shadow:0 0 30px rgba(139,92,246,.45);transition:.35s}
.journey a:hover .n{transform:scale(1.12);background:var(--violet);color:#0b0b14}
.journey b{display:block;font-size:22px;letter-spacing:-.02em}.journey span{color:var(--dim);font-size:14.5px}

/* odometer */
.odo{display:inline-flex;gap:8px;padding:26px;border-radius:26px;background:linear-gradient(180deg,#0e0e18,#06060a);border:1px solid var(--line);
box-shadow:0 40px 120px -50px var(--pink)}
.wheel{width:74px;height:104px;overflow:hidden;border-radius:14px;background:#12121f;border:1px solid var(--line);box-shadow:inset 0 12px 22px rgba(0,0,0,.7)}
.wheel div{display:flex;flex-direction:column;font:800 72px/104px var(--mono);text-align:center;animation:roll 5s cubic-bezier(.7,0,.3,1) infinite}
.wheel span{height:104px}.wheel .z{color:var(--red);text-shadow:0 0 18px var(--red)}
.w2 div{animation-delay:.05s}.w3 div{animation-delay:.1s}.w4 div{animation-delay:.15s}.w5 div{animation-delay:.2s}.w6 div{animation-delay:.25s}
@keyframes roll{0%,50%{transform:translateY(0)}64%,94%{transform:translateY(-104px)}100%{transform:translateY(0)}}

/* incident timeline */
.tl{position:relative;display:grid;grid-template-columns:repeat(3,1fr);gap:22px;margin-top:40px}
.tl:before{content:"";position:absolute;left:0;right:0;top:11px;height:2px;background:linear-gradient(90deg,transparent,var(--pink),var(--violet),transparent)}
.tl a{text-decoration:none;display:block;padding-top:40px;position:relative}
.tl a:before{content:"";position:absolute;top:2px;left:0;width:20px;height:20px;border-radius:50%;background:var(--pink);box-shadow:0 0 0 6px rgba(255,61,154,.18),0 0 26px var(--pink)}
.tl .yr{font:800 clamp(54px,7vw,92px)/.9 var(--sans);letter-spacing:-.06em;background:linear-gradient(180deg,#fff,rgba(255,255,255,.25));
-webkit-background-clip:text;background-clip:text;color:transparent;transition:.3s}
.tl a:hover .yr{background:linear-gradient(90deg,var(--pink),var(--violet));-webkit-background-clip:text;background-clip:text}
.tl b{display:block;font-size:19px;margin:12px 0 6px;letter-spacing:-.01em}.tl em{font:12px var(--mono);color:var(--violet);font-style:normal}

/* input space canvas */
.spacewrap{position:relative;border-radius:28px;border:1px solid var(--line);background:rgba(0,0,0,.35);padding:18px;overflow:hidden}
#space{width:100%;height:auto;display:block}
.spacecap{display:flex;justify-content:space-between;align-items:center;gap:16px;margin-top:16px;flex-wrap:wrap}
.spacecap .ph{font:700 clamp(18px,2.2vw,26px) var(--sans);letter-spacing:-.02em;min-height:1.3em;transition:color .3s}
.legend{display:flex;gap:18px;font:12px var(--mono);color:var(--dim)}
.legend i{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:6px;vertical-align:-1px}

/* test vs proof */
.vs2{display:grid;grid-template-columns:1fr auto 1fr;gap:26px;align-items:center}
.vs2 .side{padding:30px;border-radius:26px;border:1px solid var(--line);background:var(--glass)}
.vs2 .ico{font:800 64px/1 var(--mono)}.vs2 h3{font-size:26px;letter-spacing:-.02em;margin:14px 0 6px}.vs2 p{color:var(--dim);margin:0}
.vs2 .or{font:700 14px var(--mono);color:var(--faint)}

/* race */
.race{position:relative;border-radius:30px;border:1px solid var(--line);background:linear-gradient(180deg,rgba(14,14,26,.85),rgba(5,5,10,.9));padding:26px 26px 18px;overflow:hidden}
.lane{display:grid;grid-template-columns:150px 1fr;align-items:center;gap:16px;height:74px}
.who{display:flex;align-items:center;gap:10px;font-weight:600;font-size:15px}
.who i{width:34px;height:34px;border-radius:50%;display:grid;place-items:center;font:700 13px var(--mono);font-style:normal;color:#07070b}
.trk{position:relative;height:3px;background:repeating-linear-gradient(90deg,rgba(255,255,255,.14) 0 10px,transparent 10px 18px)}
.run{position:absolute;top:50%;left:0;width:22px;height:22px;margin:-11px 0 0 -11px;border-radius:50%;background:#fff;box-shadow:0 0 22px #fff}
.badge{position:absolute;right:0;top:50%;transform:translateY(-50%);padding:6px 12px;border-radius:999px;font:700 12.5px var(--mono);opacity:0;white-space:nowrap}
.gate{position:absolute;top:10px;bottom:34px;left:calc(150px + 26px + 16px + (100% - 150px - 52px - 16px)*.62);width:3px;
background:linear-gradient(180deg,transparent,var(--cyan),transparent);box-shadow:0 0 24px var(--cyan)}
.gate span{position:absolute;bottom:-26px;left:50%;transform:translateX(-50%);font:700 11px var(--mono);letter-spacing:.12em;color:var(--cyan);white-space:nowrap}
.r1 .run{animation:r1 8s linear infinite}.r1 .badge{animation:b1 8s infinite}
.r2 .run{animation:r2 8s linear infinite}.r2 .badge{animation:b2 8s infinite}
.r3 .run{animation:r3 8s linear infinite}.r3 .badge{animation:b3 8s infinite}
.r4 .run{animation:r4 8s linear infinite}.r4 .badge{animation:b4 8s infinite}
@keyframes r2{0%{left:0;background:#fff;opacity:1}18%{left:62%;background:#fff;box-shadow:0 0 22px #fff}20%{left:62%;background:var(--red);box-shadow:0 0 30px var(--red)}
 26%{left:55%;opacity:1;background:var(--red)}40%,100%{left:55%;opacity:0;background:var(--red)}}
@keyframes b2{0%,19%{opacity:0}22%,92%{opacity:1}100%{opacity:0}}
@keyframes r1{0%{left:0;background:#fff}28%{left:62%;background:#fff}30%{left:62%;background:var(--lime);box-shadow:0 0 30px var(--lime)}
 42%,94%{left:72%;background:var(--lime);box-shadow:0 0 30px var(--lime)}100%{left:72%;opacity:0}}
@keyframes b1{0%,30%{opacity:0;transform:translateY(-50%) scale(.6)}34%{opacity:1;transform:translateY(-50%) scale(1.15)}38%,92%{opacity:1;transform:translateY(-50%) scale(1)}100%{opacity:0}}
@keyframes r4{0%{left:0;background:#fff;opacity:1}38%{left:62%;background:#fff}40%{left:62%;background:var(--red);box-shadow:0 0 30px var(--red)}
 46%{left:56%;opacity:1}58%,100%{left:56%;opacity:0;background:var(--red)}}
@keyframes b4{0%,39%{opacity:0}43%,92%{opacity:1}100%{opacity:0}}
@keyframes r3{0%{left:0;background:#fff}52%{left:62%;background:#fff}54%{left:62%;background:var(--lime)}64%,94%{left:72%;background:rgba(163,230,53,.5);box-shadow:none}100%{left:72%;opacity:0}}
@keyframes b3{0%,54%{opacity:0}58%,92%{opacity:1}100%{opacity:0}}
.badge.ok{background:rgba(163,230,53,.16);color:var(--lime);box-shadow:0 0 30px -6px var(--lime)}
.badge.no{background:rgba(251,113,133,.14);color:var(--red)}
.badge.late{background:rgba(255,255,255,.06);color:var(--dim)}

/* steps strip */
.steps{display:grid;grid-template-columns:repeat(6,1fr);gap:10px;position:relative}
.steps:before{content:"";position:absolute;top:31px;left:8%;right:8%;height:2px;background:var(--line)}
.steps div{text-align:center;position:relative}
.steps i{display:grid;place-items:center;width:62px;height:62px;margin:0 auto 12px;border-radius:20px;font:700 22px var(--mono);font-style:normal;
background:#0d0d18;border:1px solid var(--line);animation:lit 9s infinite}
.steps b{font-size:15px}
.steps div:nth-child(2) i{animation-delay:1.5s}.steps div:nth-child(3) i{animation-delay:3s}.steps div:nth-child(4) i{animation-delay:4.5s}
.steps div:nth-child(5) i{animation-delay:6s}.steps div:nth-child(6) i{animation-delay:7.5s}
@keyframes lit{0%,16%{background:linear-gradient(135deg,var(--pink),var(--violet));border-color:transparent;box-shadow:0 0 34px var(--pink);color:#fff}
 22%,100%{background:#0d0d18;box-shadow:none;color:var(--ink)}}

/* translation chips */
.xl{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}
.xl div{padding:22px;border-radius:22px;border:1px solid var(--line);background:var(--glass)}
.xl s{display:block;text-decoration:none;font:600 13px var(--mono);color:var(--faint)}
.xl b{display:block;font-size:24px;letter-spacing:-.02em;margin-top:4px}
.xl s:after{content:"  →";color:var(--pink)}

.cheats{display:flex;flex-wrap:wrap;gap:10px;justify-content:center;max-width:900px;margin:30px auto 0}
.cheats span{position:relative;padding:12px 18px;border-radius:14px;border:1px solid rgba(251,113,133,.25);background:rgba(251,113,133,.05);font:600 15px var(--mono);color:var(--dim)}
.cheats span:after{content:"";position:absolute;left:12px;right:12px;top:50%;height:2px;background:var(--red);transform:scaleX(0);transform-origin:left;
animation:strike 6s infinite}
.cheats span:nth-child(2):after{animation-delay:.3s}.cheats span:nth-child(3):after{animation-delay:.6s}.cheats span:nth-child(4):after{animation-delay:.9s}
.cheats span:nth-child(5):after{animation-delay:1.2s}.cheats span:nth-child(6):after{animation-delay:1.5s}.cheats span:nth-child(7):after{animation-delay:1.8s}
.cheats span:nth-child(8):after{animation-delay:2.1s}
@keyframes strike{0%,10%{transform:scaleX(0)}22%,90%{transform:scaleX(1)}100%{transform:scaleX(0)}}
.cheats .live{border-color:var(--red);color:var(--ink)}

/* live: numbers + orbit */
.nums{display:grid;grid-template-columns:repeat(2,1fr);gap:26px 34px;margin-top:34px}
.nums div{border-left:2px solid var(--violet);padding-left:16px}
.nums b{display:block;font:800 clamp(44px,5vw,64px)/1 var(--sans);letter-spacing:-.05em}
.nums span{font:12px var(--mono);color:var(--dim);text-transform:uppercase;letter-spacing:.1em}
.orbit{position:relative;width:min(480px,100%);aspect-ratio:1;margin:0 auto}
.ring{position:absolute;inset:8%;border-radius:50%;border:1px dashed rgba(139,92,246,.4)}
.ring.r2{inset:24%;border-color:rgba(34,211,238,.25)}
.core{position:absolute;inset:37%;border-radius:50%;display:grid;place-items:center;text-align:center;
background:radial-gradient(circle,rgba(34,211,238,.35),rgba(139,92,246,.2) 60%,transparent 72%);}
.core b{font-size:17px}.core span{display:block;font:11px var(--mono);color:var(--cyan)}
.core:before,.core:after{content:"";position:absolute;inset:-6%;border-radius:50%;border:2px solid var(--cyan);animation:ping 3s ease-out infinite;opacity:0}
.core:after{animation-delay:1.5s}
@keyframes ping{0%{transform:scale(.7);opacity:.8}100%{transform:scale(2.3);opacity:0}}
.spin{position:absolute;inset:8%;animation:spin 40s linear infinite}
.sat{position:absolute;left:50%;top:0;width:0;height:0}
.sat div{position:absolute;transform:translate(-50%,-50%);animation:spin 40s linear infinite reverse;text-align:center;white-space:nowrap}
.sat i{display:block;width:54px;height:54px;margin:0 auto 6px;border-radius:50%;display:grid;place-items:center;font:700 14px var(--mono);font-style:normal;color:#07070b}
.sat b{font:600 12.5px var(--mono)}
@keyframes spin{to{transform:rotate(360deg)}}
.c-ok{background:linear-gradient(135deg,var(--lime),var(--cyan));box-shadow:0 0 30px rgba(163,230,53,.6)}
.c-bad{background:linear-gradient(135deg,var(--red),var(--pink));box-shadow:0 0 30px rgba(251,113,133,.5)}
.c-idle{background:#2a2840;color:var(--dim)!important}
.c-ref{background:linear-gradient(135deg,var(--cyan),var(--violet))}

/* terminal */
.win{border-radius:22px;border:1px solid var(--line);background:rgba(3,3,8,.85);overflow:hidden;box-shadow:0 50px 140px -60px var(--violet)}
.win .bar{display:flex;gap:8px;align-items:center;padding:13px 16px;border-bottom:1px solid var(--line);font:12px var(--mono);color:var(--faint)}
.win .bar i{width:12px;height:12px;border-radius:50%;background:#3a3850}.win .bar i:nth-child(1){background:#ff5f57}.win .bar i:nth-child(2){background:#febc2e}.win .bar i:nth-child(3){background:#28c840}
.win .bar span{margin-left:10px}
.tb{padding:20px 22px;font:14px/1.9 var(--mono);min-height:260px;overflow-x:auto}
.tb div{white-space:pre}.tb .c{color:var(--pink)}.tb .f{color:var(--faint)}.tb .ok{color:var(--lime)}.tb .bad{color:var(--red)}.tb b{color:var(--ink)}
.tb .cur{display:inline-block;width:9px;height:17px;background:var(--cyan);vertical-align:-3px;animation:blinkc 1s steps(1) infinite}
@keyframes blinkc{50%{opacity:0}}
html.js .tb.go div{opacity:0;transform:translateX(-6px);transition:opacity .35s,transform .35s}
html.js .tb.go div.on{opacity:1;transform:none}

/* delivery with stamp */
.deliv{position:relative}
.deliv pre{margin:0;padding:26px;border-radius:22px;background:rgba(0,0,0,.55);border:1px solid var(--line);font:14px/1.7 var(--mono);overflow-x:auto}
.stamp{position:absolute;right:-14px;top:-30px;width:150px;height:150px;border-radius:50%;display:grid;place-items:center;text-align:center;
border:3px solid var(--lime);color:var(--lime);transform:rotate(-14deg);background:rgba(10,20,5,.82);backdrop-filter:blur(4px);
box-shadow:0 0 50px -10px var(--lime);font:800 13px/1.3 var(--mono);letter-spacing:.08em}
.stamp big{display:block;font-size:30px}
html.js .stamp{transform:rotate(-14deg) scale(2.4);opacity:0;transition:transform .5s cubic-bezier(.3,1.6,.5,1) .5s,opacity .3s .5s}
html.js .rv.in .stamp{transform:rotate(-14deg) scale(1);opacity:1}
.meta{margin-top:14px;font:12.5px var(--mono);color:var(--faint)}

table{width:100%;border-collapse:collapse;font-size:14px}
th{text-align:left;font:500 11px var(--mono);color:var(--dim);text-transform:uppercase;letter-spacing:.1em;padding:12px 14px;border-bottom:1px solid var(--line)}
td{padding:13px 14px;border-bottom:1px solid var(--line)}
.tw{overflow-x:auto;border:1px solid var(--line);border-radius:22px;background:var(--glass)}
.sub{color:var(--dim);margin:0 0 20px}

/* evidence bento */
.bento{display:grid;grid-template-columns:repeat(4,1fr);grid-auto-rows:minmax(190px,auto);gap:16px}
.tile{border-radius:26px;border:1px solid var(--line);background:var(--glass);padding:26px;position:relative;overflow:hidden}
.tile.w2{grid-column:span 2}.tile.h2{grid-row:span 2}
.tile .k{font:600 11.5px var(--mono);color:var(--dim);letter-spacing:.12em;text-transform:uppercase}
.tile .huge{font:800 clamp(64px,8vw,118px)/.9 var(--sans);letter-spacing:-.06em;margin:14px 0 8px}
.tile p{color:var(--dim);margin:0}
.tile.glow{background:radial-gradient(circle at 80% 0%,rgba(255,61,154,.22),transparent 55%),var(--glass)}
.code2{display:grid;gap:12px;margin-top:22px}
.code2 div{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:16px 18px;border-radius:16px;background:rgba(0,0,0,.45);font:15px var(--mono)}
.code2 .y{border:1px solid rgba(163,230,53,.4)}.code2 .n{border:1px solid rgba(251,113,133,.35);color:var(--dim)}
.code2 em{font-style:normal;font-weight:800;font-size:13px}.code2 .y em{color:var(--lime)}.code2 .n em{color:var(--red)}
@property --p{syntax:'<number>';inherits:false;initial-value:0}
.rings{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:18px}
.ringc{text-align:center}
.ringc i{display:grid;place-items:center;width:100%;max-width:110px;aspect-ratio:1;margin:0 auto 8px;border-radius:50%;font:800 20px var(--mono);font-style:normal;
background:radial-gradient(closest-side,#0a0a12 76%,transparent 78% 100%),conic-gradient(var(--c) calc(var(--p)*1%),rgba(255,255,255,.07) 0);
transition:--p 1.6s ease}
html.js .ringc i{--p:0!important}html.js .rv.in .ringc i{--p:var(--t)!important}
.ringc span{font:12px var(--mono);color:var(--dim)}
.lang{font:700 13px var(--mono);margin-top:18px;color:var(--ink)}

/* business flywheel */
.fly{position:relative;width:min(520px,100%);aspect-ratio:1;margin:0 auto}
.fly .loop{position:absolute;inset:14%;border-radius:50%;border:2px dashed rgba(139,92,246,.5);animation:spin 30s linear infinite}
.fly .mid{position:absolute;inset:36%;border-radius:50%;display:grid;place-items:center;text-align:center;font-weight:800;font-size:20px;letter-spacing:-.02em;
background:radial-gradient(circle,rgba(255,61,154,.3),transparent 70%)}
.fly .nd{position:absolute;width:36%;transform:translate(-50%,-50%);text-align:center;padding:16px;border-radius:20px;background:rgba(10,10,20,.9);border:1px solid var(--line)}
.fly .nd b{display:block;font-size:16px}.fly .nd span{font-size:13px;color:var(--dim)}
.fly .nd i{display:block;font:700 11px var(--mono);font-style:normal;color:var(--pink);margin-bottom:4px}
.n1{left:50%;top:12%}.n2{left:81%;top:50%}.n3{left:50%;top:88%}.n4{left:19%;top:50%}
.cols{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.cols div{padding:26px;border-radius:24px;border:1px solid var(--line);background:var(--glass)}
.cols i{font:700 12px var(--mono);font-style:normal;color:var(--cyan)}.cols b{display:block;font-size:21px;letter-spacing:-.02em;margin:8px 0}.cols span{color:var(--dim);font-size:15px}

/* next chapter */
.next{display:flex;justify-content:space-between;align-items:center;gap:16px;padding:34px 36px;border-radius:28px;text-decoration:none;
background:linear-gradient(135deg,rgba(255,61,154,.2),rgba(139,92,246,.16));border:1px solid rgba(255,61,154,.35);margin:40px 0;transition:.3s}
.next:hover{transform:translateY(-3px);box-shadow:0 30px 80px -30px var(--pink)}
.next span{font:600 12px var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--dim)}
.next b{display:block;font-size:clamp(26px,3.4vw,40px);letter-spacing:-.03em;margin-top:6px}
.next i{font-style:normal;font-size:40px;transition:transform .3s}.next:hover i{transform:translateX(8px)}
footer{color:var(--faint);font-size:13px;border-top:1px solid var(--line);padding-top:22px}

@media (max-width:900px){
 .split,.vs2{grid-template-columns:1fr}.vs2 .or{text-align:center}
 .journey,.tl,.cols{grid-template-columns:1fr}.journey:before,.tl:before{display:none}
 .steps{grid-template-columns:repeat(3,1fr);row-gap:24px}.steps:before{display:none}
 .xl{grid-template-columns:repeat(2,1fr)}
 .bento{grid-template-columns:1fr 1fr}.tile.w2{grid-column:span 2}
 .lane{grid-template-columns:96px 1fr}.who{font-size:13px}.who i{width:28px;height:28px}
 .gate{left:calc(96px + 26px + 16px + (100% - 96px - 52px - 16px)*.62)}
 .badge{font-size:11px;padding:4px 9px}
 .wheel{width:44px;height:64px}.wheel div{font-size:44px;line-height:64px}.wheel span{height:64px}.odo{padding:16px;gap:5px}
 @keyframes roll{0%,50%{transform:translateY(0)}64%,94%{transform:translateY(-64px)}100%{transform:translateY(0)}}
 .stamp{width:110px;height:110px;right:-4px;top:-40px;font-size:10px}.stamp big{font-size:22px}
 .fly .nd{width:46%;padding:10px}.fly .nd span{display:none}
}
@media (max-width:560px){.outs{grid-template-columns:1fr}.out .v{font-size:42px}.bento{grid-template-columns:1fr}.tile.w2{grid-column:auto}.xl{grid-template-columns:1fr}}
@media (prefers-reduced-motion:reduce){*,*:before,*:after{animation:none!important;transition:none!important}html.js .rv{opacity:1;transform:none}}
"""

JS = r"""
(() => {
  const d = document, root = d.documentElement;
  root.classList.add('js');
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!('IntersectionObserver' in window)) { root.classList.remove('js'); return; }
  const io = new IntersectionObserver(es => es.forEach(e => {
    if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
  }), { threshold: 0.18 });
  const seen = el => { const r = el.getBoundingClientRect(); return r.top < innerHeight && r.bottom > 0; };
  d.querySelectorAll('.rv').forEach(el => seen(el) ? el.classList.add('in') : io.observe(el));
  // never leave content hidden if the observer is slow or unsupported
  setTimeout(() => d.querySelectorAll('.rv:not(.in)').forEach(el => seen(el) && el.classList.add('in')), 1200);

  const when = (el, fn) => { if (seen(el)) return fn();
    const o = new IntersectionObserver(es => { if (es[0].isIntersecting) { o.disconnect(); fn(); } }, { threshold: .25 }); o.observe(el); };

  // count-up numbers
  d.querySelectorAll('[data-count]').forEach(el => {
    const end = +el.dataset.count; if (still || !end) return;
    when(el, () => { const t0 = performance.now(); const f = t => { const k = Math.min(1, (t - t0) / 1200);
        el.textContent = Math.round(end * (1 - Math.pow(1 - k, 3))).toLocaleString(); if (k < 1) requestAnimationFrame(f); };
      requestAnimationFrame(f); });
  });

  // the break-it toy: average two numbers in a box that holds 0..255
  const toy = d.querySelector('.toy');
  if (toy) {
    const A = toy.querySelector('#a'), B = toy.querySelector('#b');
    const put = (k, v) => toy.querySelectorAll('[data-k="' + k + '"]').forEach(n => n.textContent = v);
    const draw = () => {
      const a = +A.value, b = +B.value, sum = a + b, wrapped = sum & 255;
      const textbook = wrapped >> 1, proven = (a & b) + ((a ^ b) >> 1), truth = Math.floor(sum / 2);
      put('a', a); put('b', b); put('sum', sum); put('wrap', wrapped); put('bad', textbook); put('good', proven); put('truth', truth);
      toy.classList.toggle('over', textbook !== truth);
      toy.querySelector('.fill').style.width = Math.min(sum, 255) / 510 * 100 + '%';
      toy.querySelector('.spill').style.width = Math.max(0, sum - 255) / 510 * 100 + '%';
    };
    let touched = false;
    [A, B].forEach(s => s.addEventListener('input', () => { touched = true; draw(); }));
    draw();
    if (!still) {  // play the story once: both agree, then the box overflows
      A.value = 90; B.value = 60; draw();
      when(toy, () => {
        setTimeout(() => { const t0 = performance.now();
          const f = t => { if (touched) return; const k = Math.min(1, (t - t0) / 2600), e = k < .5 ? 2*k*k : 1 - Math.pow(-2*k + 2, 2) / 2;
            A.value = Math.round(90 + 110 * e); B.value = Math.round(60 + 90 * e); draw(); if (k < 1) requestAnimationFrame(f); };
          requestAnimationFrame(f); }, 900); });
    }
  }

  // input space: a few tests, one hidden bug, then a proof that covers everything
  const cv = d.getElementById('space');
  if (cv) {
    const ctx = cv.getContext('2d'), cap = d.getElementById('spacecap');
    const cols = 40, rows = 12, gap = 6;
    const tests = [27, 61, 108, 150, 203, 266, 331, 402, 455], bug = 297;
    const size = () => { const w = cv.clientWidth, r = devicePixelRatio || 1, cell = (w - gap * (cols - 1)) / cols;
      cv.width = w * r; cv.height = (cell * rows + gap * (rows - 1)) * r; ctx.setTransform(r, 0, 0, r, 0, 0); return cell; };
    let cell = size(); addEventListener('resize', () => cell = size());
    const phases = [[0, 'A test suite tries a handful of inputs…', '#22d3ee'], [3.6, '…every one passes. But this input breaks the code.', '#fb7185'],
                    [6.6, 'A proof checks every input at once.', '#a3e635']];
    let last = '';
    const rr = (x, y, s, c, glow) => { ctx.fillStyle = c; ctx.shadowColor = glow ? c : 'transparent'; ctx.shadowBlur = glow ? 14 : 0;
      ctx.beginPath(); ctx.roundRect ? ctx.roundRect(x, y, s, s, 4) : ctx.rect(x, y, s, s); ctx.fill(); };
    const frame = now => {
      const t = still ? 9.5 : (now / 1000) % 11.5;
      ctx.clearRect(0, 0, cv.width, cv.height);
      const sweep = t < 6.6 ? -1 : Math.min(1, (t - 6.6) / 2.4) * (cols + 4);
      for (let i = 0; i < cols * rows; i++) {
        const x = (i % cols) * (cell + gap), y = Math.floor(i / cols) * (cell + gap), c = i % cols;
        let col = 'rgba(255,255,255,0.07)', glow = false;
        const ti = tests.indexOf(i);
        if (ti >= 0 && t > ti * 0.35 && t < 9.5) { col = '#22d3ee'; glow = true; }
        if (i === bug && t > 3.6 && t < 6.6 + 0.4) { col = (Math.floor(t * 4) % 2) ? '#fb7185' : '#ff3d9a'; glow = true; }
        if (sweep >= 0 && c < sweep) { col = c > sweep - 3 ? '#d9f99d' : '#a3e635'; glow = c > sweep - 3; if (c <= sweep - 3) col = 'rgba(163,230,53,0.75)'; }
        rr(x, y, cell, col, glow);
      }
      const p = [...phases].reverse().find(p => t >= p[0]);
      if (p && p[1] !== last && cap) { cap.textContent = p[1]; cap.style.color = p[2]; last = p[1]; }
      if (!still) requestAnimationFrame(frame);
    };
    requestAnimationFrame(frame);
  }

  // validator log: lines appear one by one when the window scrolls into view
  d.querySelectorAll('.tb').forEach(tb => {
    if (still) return; tb.classList.add('go');
    const lines = [...tb.querySelectorAll('div')];
    when(tb, () => lines.forEach((l, i) => setTimeout(() => l.classList.add('on'), 300 + i * 420)));
  });
})();
"""
