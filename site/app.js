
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
