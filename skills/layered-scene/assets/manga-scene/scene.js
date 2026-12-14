/* 分層場景樣板：不依賴任何簡報引擎，自帶「步驟推進＋縮放置中」。
 * 用法見 demo.html。每個場景 = 一個 .scene；步驟由 st-N 決定畫面（可倒退、可跳頁）。
 * 若要放進既有的簡報引擎，只取 layers()／cover()／chapter() 產生的 HTML，與 scene.css 的 .lay* 規則即可。 */
(function () {
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  /* 放射效果線：固定種子，每次畫面都一樣（重播性） */
  function speedLines(svg, cx = 50, cy = 52, count = 56, color = 'var(--red)') {
    let seed = Math.round(cx * 31 + cy * 17 + count);
    const r = () => (seed = (seed * 9301 + 49297) % 233280) / 233280;
    let d = '';
    for (let i = 0; i < count; i++) {
      const a = (i / count) * Math.PI * 2 + r() * 0.18, w = 0.006 + r() * 0.03, r0 = 120 + r() * 260, r1 = 1500;
      const p = (ang, rad) => `${(cx * 10 + Math.cos(ang) * rad).toFixed(1)},${(cy * 10 + Math.sin(ang) * rad).toFixed(1)}`;
      d += `M${p(a, r0)}L${p(a - w, r1)}L${p(a + w, r1)}Z`;
    }
    svg.setAttribute('viewBox', '0 0 1000 1000');
    svg.setAttribute('preserveAspectRatio', 'none');
    svg.classList.add('speed-lines');
    svg.innerHTML = `<path d="${d}" fill="${color}"/>`;
  }

  /* 場景骨架：背景 → 效果線 → 白斜條 → 紅色大色塊 → [主層] → 近景碎片；flat 是不受景深影響的平貼層（字標等） */
  const layers = (inner, flat = '') => `
    <div class="lay"><div class="lay-world">
      <div class="lay-l z-bg"><div class="l-bg"></div><div class="l-dots"></div></div>
      <div class="lay-l z-lines"><svg data-speedlines></svg></div>
      <div class="lay-l z-slash"><i class="l-slash a"></i><i class="l-slash b"></i><i class="l-slash c"></i></div>
      <div class="lay-l z-band"><i class="l-band"></i></div>
      ${inner}
      <div class="lay-l z-fore"><i class="l-shard s1"></i><i class="l-shard s2"></i><i class="l-shard r1"></i><i class="l-shard w1"></i></div>
    </div>${flat}</div>`;

  const cover = (o) => layers(`
    <div class="lay-l z-main">
      <h1 class="l-title">
        <span class="l-eyebrow latin">${esc(o.eyebrow || '')}</span>
        <span class="l-h1 slab white"><span class="zh-heavy">${esc(o.line1)}</span></span>
        <span class="l-sub slab black"><span class="zh-heavy">${esc(o.line2 || '')}</span></span>
      </h1>
      ${o.extra ? `<div class="l-extra"><span class="slab black"><span class="zh-heavy">${esc(o.extra)}</span></span></div>` : ''}
    </div>`, o.flat || '');

  const chapter = (o) => layers(`
    <div class="lay-l z-lines"><div class="l-num">${esc(o.num)}</div></div>
    <div class="lay-l z-main">
      <h2 class="l-chapter-title">
        <span class="l-eyebrow latin">${esc(o.eyebrow || '')}</span>
        <span class="l-h1 slab white"><span class="zh-heavy">${esc(o.title)}</span></span>
      </h2>
      <div class="l-agenda">${(o.items || []).map((t) => `<span class="tag"><span>${esc(t)}</span></span>`).join('')}</div>
    </div>`, o.flat || '');

  /* 內容頁：背景極輕微動（.calm），標題小、內容區留給文字與圖。body 放你的 HTML */
  const content = (o) => layers(`
    <div class="lay-l z-main">
      <header class="c-head"><span class="slab"><span class="zh-heavy">${esc(o.title)}</span></span><span class="latin c-eyebrow">${esc(o.eyebrow || '')}</span></header>
      <div class="c-body">${o.body || ''}</div>
    </div>`, o.flat || '');

  /* 最小播放器：scenes = [{html, steps}]，方向鍵／空白／滑鼠點擊推進 */
  function play(stage, scenes) {
    const els = scenes.map((s) => { const e = document.createElement('section'); e.className = 'scene' + (s.calm ? ' calm' : ''); e.hidden = true; e.innerHTML = s.html; stage.appendChild(e); e.querySelectorAll('svg[data-speedlines]').forEach((v) => speedLines(v)); return e; });
    let cur = -1, step = 0;
    const set = (i, n) => {
      i = Math.max(0, Math.min(els.length - 1, i)); n = Math.max(0, Math.min(scenes[i].steps || 0, n));
      if (i !== cur) { if (cur >= 0) { els[cur].hidden = true; els[cur].classList.remove('is-active'); } cur = i; els[i].hidden = false; els[i].classList.add('is-active'); }
      step = n; for (let k = 1; k <= (scenes[i].steps || 0); k++) els[i].classList.toggle('st-' + k, k <= n);
      history.replaceState(null, '', `#${i + 1}.${n}`);
    };
    const next = () => (step < (scenes[cur].steps || 0) ? set(cur, step + 1) : set(cur + 1, 0));
    const prev = () => (step > 0 ? set(cur, step - 1) : cur > 0 && set(cur - 1, scenes[cur - 1].steps || 0));
    addEventListener('keydown', (e) => { if (e.key === 'ArrowRight' || e.key === ' ' || e.key === 'PageDown') { e.preventDefault(); next(); } else if (e.key === 'ArrowLeft' || e.key === 'PageUp') { e.preventDefault(); prev(); } else if (e.key === 'Home') set(0, 0); });
    addEventListener('click', next);
    const fit = () => { const s = Math.min(innerWidth / 1920, innerHeight / 1080); stage.style.transform = `translate(${(innerWidth - 1920 * s) / 2}px,${(innerHeight - 1080 * s) / 2}px) scale(${s})`; };
    addEventListener('resize', fit); fit();
    const m = location.hash.match(/^#(\d+)(?:\.(\d+))?$/);
    set(m ? +m[1] - 1 : 0, m ? +(m[2] || 0) : 0);
  }

  window.LayerScene = { layers, cover, chapter, content, play, speedLines };
})();
