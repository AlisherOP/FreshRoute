/* FreshRoute motion layer.
 * Adds life to every page without touching the templates much: elements are
 * picked up by their existing classes, plus a few opt-in data attributes:
 *   data-fx-words         split a headline into words that rise in
 *   data-count            animate a number counting up when it scrolls into view
 *   data-live-filter="s"  filter elements matching selector s as you type
 *   data-typewriter='[]'  cycle example searches through an input's placeholder
 *   data-depth="n"        parallax layer inside a [data-parallax] scene
 *   data-fx-toast         flash message that slides in and auto-hides
 */
(() => {
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const finePointer = window.matchMedia('(pointer: fine)').matches;
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const main = $('main');

  /* ---------- Living background ---------- */
  const aurora = document.createElement('div');
  aurora.className = 'fx-aurora';
  aurora.setAttribute('aria-hidden', 'true');
  aurora.innerHTML = '<i></i><i></i><i></i>';
  document.body.prepend(aurora);

  /* ---------- Scroll progress, header state, back-to-top ---------- */
  const progress = document.createElement('div');
  progress.className = 'fx-progress';
  document.body.append(progress);

  const toTop = document.createElement('button');
  toTop.type = 'button';
  toTop.className = 'fx-top';
  toTop.setAttribute('aria-label', 'Back to top');
  toTop.innerHTML = '<span class="material-symbols-outlined">arrow_upward</span>';
  toTop.addEventListener('click', () => window.scrollTo({ top: 0, behavior: reduceMotion ? 'auto' : 'smooth' }));
  document.body.append(toTop);

  const header = $('header.fixed');
  let scrollQueued = false;
  function onScroll() {
    if (scrollQueued) return;
    scrollQueued = true;
    requestAnimationFrame(() => {
      const y = window.scrollY;
      const max = document.documentElement.scrollHeight - window.innerHeight;
      progress.style.transform = `scaleX(${max > 0 ? Math.min(y / max, 1) : 0})`;
      if (header) header.classList.toggle('fx-scrolled', y > 12);
      toTop.classList.toggle('is-on', y > 700);
      scrollQueued = false;
    });
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  /* ---------- Cursor glow ---------- */
  let pointer = { x: window.innerWidth / 2, y: window.innerHeight / 3 };
  if (finePointer && !reduceMotion) {
    const glow = document.createElement('div');
    glow.className = 'fx-cursor-glow';
    document.body.append(glow);
    let glowQueued = false;
    window.addEventListener('pointermove', (e) => {
      pointer = { x: e.clientX, y: e.clientY };
      glow.classList.add('is-on');
      if (glowQueued) return;
      glowQueued = true;
      requestAnimationFrame(() => {
        glow.style.transform = `translate3d(${pointer.x}px, ${pointer.y}px, 0)`;
        glowQueued = false;
      });
    }, { passive: true });
    document.addEventListener('pointerleave', () => glow.classList.remove('is-on'));
  } else {
    window.addEventListener('pointerdown', (e) => { pointer = { x: e.clientX, y: e.clientY }; }, { passive: true });
  }
  // Remember where the last click happened (used by the fly-to-cart effect).
  window.addEventListener('pointerdown', (e) => { pointer = { x: e.clientX, y: e.clientY }; }, { passive: true, capture: true });

  /* ---------- Headline words ---------- */
  $$('[data-fx-words]').forEach((el) => {
    if (reduceMotion) return;
    let i = 0;
    const wrap = (node) => {
      const span = document.createElement('span');
      span.className = 'fx-word';
      span.style.setProperty('--fx-delay', `${120 + i++ * 70}ms`);
      return span;
    };
    Array.from(el.childNodes).forEach((node) => {
      if (node.nodeType === Node.TEXT_NODE) {
        const frag = document.createDocumentFragment();
        node.textContent.split(/(\s+)/).forEach((part) => {
          if (!part) return;
          if (/^\s+$/.test(part)) { frag.append(part); return; }
          const span = wrap();
          span.textContent = part;
          frag.append(span);
        });
        node.replaceWith(frag);
      } else if (node.nodeType === Node.ELEMENT_NODE) {
        const span = wrap();
        node.replaceWith(span);
        span.append(node);
      }
    });
  });

  /* ---------- Scroll reveal ---------- */
  if (main && 'IntersectionObserver' in window && !reduceMotion) {
    const selector = [
      'main h1', 'main h2', 'main section > p', 'main .grid > *', 'main form', 'main aside',
      'main table', 'main section', 'main article', 'main [data-reveal]',
    ].join(',');
    let candidates = $$(selector).filter((el) =>
      !el.closest('[data-fx-words], [data-no-reveal], [data-fx-toast], header, .fx-word') &&
      !el.hasAttribute('data-fx-words'));
    // Only animate the innermost blocks, so a section and its cards don't both move.
    const set = new Set(candidates);
    candidates = candidates.filter((el) => !candidates.some((other) => other !== el && el.contains(other) && set.has(other)));

    const io = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add('fx-in');
        io.unobserve(entry.target);
      });
    }, { rootMargin: '0px 0px -6% 0px', threshold: 0.04 });

    candidates.forEach((el) => {
      const parent = el.parentElement;
      let delay = 0;
      if (parent && parent.classList.contains('grid')) {
        delay = Math.min(Array.prototype.indexOf.call(parent.children, el), 8) * 80;
      }
      el.style.setProperty('--fx-delay', `${delay}ms`);
      el.classList.add('fx-reveal');
      io.observe(el);
    });
    // Never leave content hidden if something odd happens (e.g. printing).
    window.addEventListener('beforeprint', () => candidates.forEach((el) => el.classList.add('fx-in')));
  }

  /* ---------- Cards: spotlight + 3D tilt ---------- */
  const cards = $$('main .grid > a, main .grid > div[class*="bg-surface-container"], main a.group');
  cards.forEach((card) => {
    card.classList.add('fx-card');
    const canTilt = finePointer && !reduceMotion && card.offsetWidth < 720;
    card.addEventListener('pointermove', (e) => {
      const r = card.getBoundingClientRect();
      const px = (e.clientX - r.left) / r.width;
      const py = (e.clientY - r.top) / r.height;
      card.style.setProperty('--mx', `${px * 100}%`);
      card.style.setProperty('--my', `${py * 100}%`);
      if (!canTilt) return;
      card.classList.add('fx-tilting');
      card.style.transform = `perspective(900px) rotateX(${(0.5 - py) * 7}deg) rotateY(${(px - 0.5) * 9}deg) translateY(-6px)`;
    });
    card.addEventListener('pointerleave', () => {
      card.classList.remove('fx-tilting');
      card.style.transform = '';
    });
  });

  /* ---------- Images fade in when loaded ---------- */
  $$('main img').forEach((img) => {
    img.classList.add('fx-img');
    const done = () => img.classList.add('fx-loaded');
    if (img.complete && img.naturalWidth) done();
    else { img.addEventListener('load', done, { once: true }); img.addEventListener('error', done, { once: true }); }
  });

  /* ---------- Buttons: ripple + sheen ---------- */
  document.addEventListener('pointerdown', (e) => {
    const host = e.target.closest('button, a[class*="bg-primary"], a[class*="bg-surface-container"], a[class*="bg-secondary"], label[class*="cursor-pointer"]');
    if (!host || reduceMotion || host.classList.contains('fx-card')) return;
    if (!host.classList.contains('fx-ripple-host')) {
      host.classList.add('fx-ripple-host');
      if (getComputedStyle(host).position === 'static') host.classList.add('fx-pos');
    }
    const r = host.getBoundingClientRect();
    const size = Math.max(r.width, r.height) * 2.2;
    const dot = document.createElement('span');
    dot.className = 'fx-ripple';
    dot.style.width = dot.style.height = `${size}px`;
    dot.style.left = `${e.clientX - r.left - size / 2}px`;
    dot.style.top = `${e.clientY - r.top - size / 2}px`;
    host.append(dot);
    dot.addEventListener('animationend', () => dot.remove(), { once: true });
  });
  $$('[class*="shadow-[0_8px_24px"]').forEach((el) => el.classList.add('fx-sheen'));

  /* ---------- Counting numbers ---------- */
  function animateNumber(el) {
    const original = el.textContent.trim();
    // Handles "1,250", "1 250 сом", "4.92 ★", "21m"...
    const match = original.match(/^([^\d-]*)(-?\d(?:[\d,  ]*\d)?(?:\.\d+)?)(.*)$/);
    if (!match) return;
    const [, prefix, raw, suffix] = match;
    const target = parseFloat(raw.replace(/[,  ]/g, ''));
    if (!isFinite(target) || target === 0) return;
    const decimals = (raw.split('.')[1] || '').length;
    const separator = raw.includes(',') ? ',' : /[  ]/.test(raw) ? ' ' : '';
    const format = (n) => {
      const [whole, frac] = n.toFixed(decimals).split('.');
      const grouped = separator ? whole.replace(/\B(?=(\d{3})+(?!\d))/g, separator) : whole;
      return frac ? `${grouped}.${frac}` : grouped;
    };
    const duration = 1400;
    const start = performance.now();
    const tick = (now) => {
      const t = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(2, -10 * t);
      el.textContent = prefix + format(target * (t === 1 ? 1 : eased)) + suffix;
      if (t < 1) requestAnimationFrame(tick);
      else el.textContent = original;
    };
    requestAnimationFrame(tick);
  }
  if (!reduceMotion && 'IntersectionObserver' in window) {
    const numbers = $$('[data-count], main span.tabular-nums').filter((el) => !el.closest('table') && el.children.length === 0);
    const numberIO = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        numberIO.unobserve(entry.target);
        animateNumber(entry.target);
      });
    }, { threshold: 0.6 });
    numbers.forEach((el) => numberIO.observe(el));
  }

  /* ---------- Flash messages ---------- */
  $$('[data-fx-toast]').forEach((toast, i) => {
    toast.style.animationDelay = `${i * 90}ms`;
    toast.style.cursor = 'pointer';
    toast.title = 'Click to dismiss';
    const dismiss = () => {
      toast.classList.add('fx-out');
      toast.addEventListener('animationend', () => toast.remove(), { once: true });
    };
    toast.addEventListener('click', dismiss);
    if (toast.dataset.fxToast !== 'error') {
      const ms = 7000;
      const bar = document.createElement('span');
      bar.className = 'fx-toast-bar';
      bar.style.animationDuration = `${ms}ms`;
      toast.append(bar);
      setTimeout(dismiss, ms);
    }
  });

  /* ---------- Fly-to-cart ---------- */
  function cartTarget() {
    const options = $$('[data-cart-summary], [data-cart-count]')
      .map((el) => el.closest('button'))
      .filter((btn) => btn && btn.offsetParent !== null && !btn.closest('#cartDrawer'));
    return options[0] || null;
  }
  function burst(x, y) {
    if (reduceMotion) return;
    const colors = ['#ff5625', '#fd8b00', '#ffb5a0', '#ffd2c2'];
    for (let i = 0; i < 14; i++) {
      const s = document.createElement('span');
      s.className = 'fx-spark';
      s.style.left = `${x}px`;
      s.style.top = `${y}px`;
      s.style.background = colors[i % colors.length];
      document.body.append(s);
      const angle = (Math.PI * 2 * i) / 14;
      const dist = 26 + Math.random() * 30;
      s.animate([
        { transform: 'translate(0,0) scale(1)', opacity: 1 },
        { transform: `translate(${Math.cos(angle) * dist}px, ${Math.sin(angle) * dist}px) scale(.2)`, opacity: 0 },
      ], { duration: 650, easing: 'cubic-bezier(.22,1,.36,1)' }).onfinish = () => s.remove();
    }
  }
  function flyToCart() {
    const target = cartTarget();
    if (!target || reduceMotion) { if (target) target.classList.add('fx-bump'); return Promise.resolve(); }
    const r = target.getBoundingClientRect();
    const end = { x: r.left + r.width / 2, y: r.top + r.height / 2 };
    const start = { ...pointer };
    const orb = document.createElement('span');
    orb.className = 'fx-fly';
    orb.style.left = `${start.x}px`;
    orb.style.top = `${start.y}px`;
    document.body.append(orb);
    const dx = end.x - start.x;
    const dy = end.y - start.y;
    const lift = Math.min(-120, dy / 2 - 160);
    const anim = orb.animate([
      { transform: 'translate(0,0) scale(1.4)', opacity: 1 },
      { transform: `translate(${dx * 0.5}px, ${lift}px) scale(1.1)`, opacity: 1, offset: 0.5 },
      { transform: `translate(${dx}px, ${dy}px) scale(.5)`, opacity: .9 },
    ], { duration: 650, easing: 'cubic-bezier(.45,0,.25,1)' });
    return new Promise((resolve) => {
      anim.onfinish = () => {
        orb.remove();
        target.classList.remove('fx-bump');
        void target.offsetWidth;
        target.classList.add('fx-bump');
        burst(end.x, end.y);
        resolve();
      };
    });
  }

  /* ---------- Live filter ---------- */
  $$('[data-live-filter]').forEach((input) => {
    const items = $$(input.dataset.liveFilter);
    const empty = input.dataset.liveEmpty ? $(input.dataset.liveEmpty) : null;
    input.addEventListener('input', () => {
      const q = input.value.trim().toLowerCase();
      let shown = 0;
      items.forEach((item) => {
        const hit = !q || item.textContent.toLowerCase().includes(q);
        item.classList.toggle('fx-filtered-out', !hit);
        if (hit) shown++;
      });
      if (empty) empty.classList.toggle('hidden', shown > 0);
    });
  });

  /* ---------- Typewriter placeholders ---------- */
  $$('[data-typewriter]').forEach((input) => {
    if (reduceMotion) return;
    let words;
    try { words = JSON.parse(input.dataset.typewriter); } catch { return; }
    const base = input.getAttribute('placeholder') || '';
    let w = 0, c = 0, deleting = false;
    const step = () => {
      if (document.activeElement === input || input.value) { input.placeholder = base; setTimeout(step, 1200); return; }
      const word = words[w % words.length];
      c += deleting ? -1 : 1;
      input.placeholder = `Try “${word.slice(0, c)}”${deleting || c < word.length ? '▍' : ''}`;
      let wait = deleting ? 45 : 95;
      if (!deleting && c === word.length) { deleting = true; wait = 1600; }
      else if (deleting && c === 0) { deleting = false; w++; wait = 400; }
      setTimeout(step, wait);
    };
    setTimeout(step, 1200);
  });

  /* ---------- Mouse parallax scenes ---------- */
  if (finePointer && !reduceMotion) {
    $$('[data-parallax]').forEach((scene) => {
      const layers = $$('[data-depth]', scene);
      scene.addEventListener('pointermove', (e) => {
        const r = scene.getBoundingClientRect();
        const x = (e.clientX - r.left) / r.width - 0.5;
        const y = (e.clientY - r.top) / r.height - 0.5;
        layers.forEach((layer) => {
          const d = parseFloat(layer.dataset.depth) || 10;
          layer.style.translate = `${x * d}px ${y * d}px`;
        });
      });
      scene.addEventListener('pointerleave', () => layers.forEach((layer) => { layer.style.translate = '0 0'; }));
      layers.forEach((layer) => { layer.style.transition = 'translate .5s cubic-bezier(.22,1,.36,1)'; });
    });
  }

  /* ---------- Smooth page-to-page transition ---------- */
  if (!reduceMotion) {
    document.addEventListener('click', (e) => {
      if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      const link = e.target.closest('a[href]');
      if (!link || link.target || link.hasAttribute('download')) return;
      const url = new URL(link.href, location.href);
      if (url.origin !== location.origin) return;
      if (url.pathname === location.pathname && url.search === location.search && url.hash) return;
      if (link.getAttribute('href').startsWith('#') || url.pathname.startsWith('/admin')) return;
      e.preventDefault();
      document.body.classList.add('fx-leaving');
      setTimeout(() => { location.href = url.href; }, 180);
    });
    window.addEventListener('pageshow', (e) => { if (e.persisted) document.body.classList.remove('fx-leaving'); });
  }

  window.frFx = { burst, flyToCart };
})();
