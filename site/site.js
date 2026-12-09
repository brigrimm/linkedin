// Home page: the background drifts at a fraction of the scroll speed (parallax).
(function () {
  const bg = document.querySelector('.home-bg');
  if (!bg || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  let ticking = false;
  const update = () => {
    bg.style.transform = `translate3d(0, ${Math.round(window.scrollY * 0.35)}px, 0)`;
    ticking = false;
  };
  addEventListener('scroll', () => {
    if (!ticking) { ticking = true; requestAnimationFrame(update); }
  }, { passive: true });
  update();
})();

// Site search: dropdown under the header box, plus the full results page.
(function () {
  const root = document.body.dataset.root || '';
  let index = null;

  function load() {
    if (!index) index = fetch(root + 'assets/posts.json').then(r => r.json());
    return index;
  }

  const esc = s => s.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const reEsc = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

  function search(items, q) {
    const words = q.toLowerCase().split(/\s+/).filter(Boolean);
    if (!words.length) return [];
    return items
      .map(it => {
        const t = it.t.toLowerCase(), body = (it.d + ' ' + it.s).toLowerCase();
        let score = 0;
        for (const w of words) {
          if (t.includes(w)) score += 10;
          else if (body.includes(w)) score += 1;
          else return null;
        }
        return { it, score };
      })
      .filter(Boolean)
      .sort((a, b) => b.score - a.score)
      .map(x => x.it);
  }

  function highlight(text, q) {
    const words = q.split(/\s+/).filter(Boolean).map(reEsc);
    const safe = esc(text);
    if (!words.length) return safe;
    return safe.replace(new RegExp('(' + words.join('|') + ')', 'gi'), '<mark>$1</mark>');
  }

  function snippet(text, q, len) {
    const w = q.split(/\s+/)[0].toLowerCase();
    const i = text.toLowerCase().indexOf(w);
    if (i < 0 || text.length <= len) return text.slice(0, len);
    const start = Math.max(0, i - 40);
    return (start ? '… ' : '') + text.slice(start, start + len);
  }

  function bindClear(form) {
    const input = form.querySelector('input');
    const clear = form.querySelector('.search-clear');
    const sync = () => form.classList.toggle('has-text', !!input.value);
    input.addEventListener('input', sync);
    clear.addEventListener('click', () => { input.value = ''; sync(); input.dispatchEvent(new Event('input')); input.focus(); });
    sync();
  }

  // Header dropdown
  const form = document.querySelector('.site-header .search');
  if (form) {
    const input = form.querySelector('input');
    const drop = form.querySelector('.search-drop');
    bindClear(form);
    const close = () => { drop.hidden = true; form.classList.remove('open'); };

    input.addEventListener('focus', load);
    input.addEventListener('input', async () => {
      const q = input.value.trim();
      if (!q) return close();
      const hits = search(await load(), q);
      if (q !== input.value.trim()) return;
      const top = hits.slice(0, 4).map(h => `
        <a class="drop-item" href="${root + h.u}">
          ${h.i ? `<img src="${root + h.i}" alt="">` : '<span class="thumb-blank"></span>'}
          <div><strong>${esc(h.t)} | Brianna Grimm</strong><span>${esc(h.d)}</span></div>
        </a>`).join('');
      drop.innerHTML = (hits.length ? '<h3>Other Pages</h3>' + top : '<h3>No results</h3>') +
        `<a class="drop-all" href="${root}search/?q=${encodeURIComponent(q)}">Search all "${esc(q)}"</a>`;
      drop.hidden = false;
      form.classList.add('open');
    });
    document.addEventListener('click', e => { if (!form.contains(e.target)) close(); });
    input.addEventListener('keydown', e => { if (e.key === 'Escape') { close(); input.blur(); } });
  }

  // Full results page
  const page = document.querySelector('.search-page');
  if (page) {
    const big = page.querySelector('.search-big');
    const input = big.querySelector('input');
    const count = page.querySelector('.result-count');
    const list = page.querySelector('.results');
    const q0 = new URLSearchParams(location.search).get('q') || '';
    input.value = q0;
    if (form) form.querySelector('input').value = q0, form.classList.toggle('has-text', !!q0);
    bindClear(big);

    async function render() {
      const q = input.value.trim();
      const hits = q ? search(await load(), q) : [];
      count.textContent = q ? `${hits.length} result${hits.length === 1 ? '' : 's'} found for "${q}"` : '';
      list.innerHTML = hits.map(h => `
        <li>
          <a class="thumb" href="${root + h.u}">${h.i ? `<img src="${root + h.i}" alt="" loading="lazy">` : ''}</a>
          <div>
            <h2><a href="${root + h.u}">${highlight(h.t, q)} | Brianna Grimm</a></h2>
            <p>${highlight(snippet((h.d + ' Sources ' + h.s).trim(), q, 220), q)}</p>
          </div>
        </li>`).join('');
    }
    let t;
    input.addEventListener('input', () => {
      clearTimeout(t);
      t = setTimeout(() => {
        history.replaceState(null, '', '?q=' + encodeURIComponent(input.value.trim()));
        render();
      }, 200);
    });
    render();
  }
})();
