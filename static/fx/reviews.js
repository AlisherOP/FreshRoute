/* FreshRoute review effects (loaded only on pages that show reviews).
 *   [data-review-form]  star picker: spark burst, shockwave, energy meter, live label
 *   [data-gauge]        ring gauge that sweeps up to the rating when scrolled into view
 *   [data-bar]          rating bars that grow in, staggered
 *   [data-review-card]  holographic tilt + glare that follows the pointer
 * Only transform/opacity are animated, everything starts lazily via
 * IntersectionObserver, and prefers-reduced-motion skips the motion.
 */
(() => {
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const finePointer = window.matchMedia('(pointer: fine)').matches;
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const onView = (els, fn, threshold = 0.35) => {
    if (!('IntersectionObserver' in window)) { els.forEach(fn); return; }
    const io = new IntersectionObserver((entries) => entries.forEach((e) => {
      if (!e.isIntersecting) return;
      io.unobserve(e.target);
      fn(e.target);
    }), { threshold });
    els.forEach((el) => io.observe(el));
  };
  const easeOut = (t) => 1 - Math.pow(1 - t, 3);

  /* ---------- Star picker ---------- */
  const LEVELS = {
    1: { text: '😞 Poor', color: '#fda4af', hue: 350 },
    2: { text: '😕 Fair', color: '#fdba74', hue: 25 },
    3: { text: '🙂 Good', color: '#fde68a', hue: 45 },
    4: { text: '😋 Very good', color: '#fcd34d', hue: 40 },
    5: { text: '🤩 Excellent!', color: '#fbbf24', hue: 38 },
  };

  function burst(form, label, stars) {
    if (reduceMotion) return;
    const box = form.getBoundingClientRect();
    const r = label.getBoundingClientRect();
    const x = r.left - box.left + r.width / 2;
    const y = r.top - box.top + r.height / 2;

    const ring = document.createElement('span');
    ring.className = 'fr-shock';
    ring.style.left = `${x}px`;
    ring.style.top = `${y}px`;
    form.append(ring);
    ring.animate(
      [{ transform: 'translate(-50%,-50%) scale(.2)', opacity: 0.9 }, { transform: 'translate(-50%,-50%) scale(2.6)', opacity: 0 }],
      { duration: 650, easing: 'cubic-bezier(.2,.8,.2,1)' },
    ).onfinish = () => ring.remove();

    const count = 8 + stars * 3;
    for (let i = 0; i < count; i += 1) {
      const spark = document.createElement('span');
      spark.className = 'fr-spark';
      spark.style.left = `${x}px`;
      spark.style.top = `${y}px`;
      const angle = (Math.PI * 2 * i) / count + Math.random() * 0.5;
      const dist = 38 + Math.random() * (30 + stars * 10);
      const size = 0.5 + Math.random() * 0.9;
      form.append(spark);
      spark.animate(
        [
          { transform: `translate(-50%,-50%) scale(${size})`, opacity: 1 },
          { transform: `translate(calc(-50% + ${Math.cos(angle) * dist}px), calc(-50% + ${Math.sin(angle) * dist}px)) scale(0)`, opacity: 0 },
        ],
        { duration: 550 + Math.random() * 350, easing: 'cubic-bezier(.15,.85,.3,1)' },
      ).onfinish = () => spark.remove();
    }
  }

  $$('[data-review-form]').forEach((form) => {
    const word = form.querySelector('[data-star-word]');
    const meter = form.querySelector('.fr-meter');
    form.classList.add('fr-js');

    form.addEventListener('change', (e) => {
      if (!e.target.matches('input[type=radio]')) return;
      const stars = Number(e.target.value);
      const level = LEVELS[stars];
      const label = form.querySelector(`label[for="${e.target.id}"]`);

      form.classList.add('is-rated');
      form.style.setProperty('--rate-hue', level.hue);
      if (meter) meter.style.setProperty('--v', stars / 5);
      word.textContent = level.text;
      word.style.color = level.color;
      if (!reduceMotion) {
        word.animate(
          [{ opacity: 0, transform: 'translateY(6px) scale(.9)', filter: 'blur(4px)' }, { opacity: 1, transform: 'none', filter: 'blur(0)' }],
          { duration: 320, easing: 'cubic-bezier(.2,.8,.2,1)' },
        );
        form.animate(
          [{ boxShadow: `0 0 0 0 hsl(${level.hue} 95% 60% / .55)` }, { boxShadow: `0 0 0 14px hsl(${level.hue} 95% 60% / 0)` }],
          { duration: 700, easing: 'ease-out' },
        );
      }
      if (label) burst(form, label, stars);
    });
  });

  /* ---------- Ring gauges ---------- */
  const gauges = $$('[data-gauge]');
  if (!reduceMotion) {
    gauges.forEach((g) => g.style.setProperty('--p', 0));
    onView(gauges, (g) => {
      const target = Number(g.dataset.gauge) || 0;
      const valueEl = g.querySelector('[data-gauge-value]');
      const finalValue = Number(valueEl.dataset.gaugeValue);
      const start = performance.now();
      const duration = 1300;
      g.classList.add('is-live');
      const tick = (now) => {
        const t = Math.min((now - start) / duration, 1);
        const k = easeOut(t);
        g.style.setProperty('--p', (target * k).toFixed(2));
        valueEl.textContent = (finalValue * k).toFixed(1);
        if (t < 1) requestAnimationFrame(tick);
        else valueEl.textContent = valueEl.dataset.gaugeValue;
      };
      requestAnimationFrame(tick);
    });
  }

  /* ---------- Rating bars ---------- */
  const bars = $$('[data-bar]');
  if (!reduceMotion && bars.length) {
    bars.forEach((b) => { b.style.transform = 'scaleX(0)'; });
    onView([bars[0].closest('ul') || bars[0]], () => {
      bars.forEach((b, i) => {
        b.animate([{ transform: 'scaleX(0)' }, { transform: 'scaleX(1)' }], {
          duration: 900, delay: 120 + i * 90, easing: 'cubic-bezier(.2,.8,.2,1)', fill: 'forwards',
        }).onfinish = () => { b.style.transform = ''; };
      });
    }, 0.2);
  }

  /* ---------- Holographic review cards ---------- */
  if (finePointer && !reduceMotion) {
    $$('[data-review-card]').forEach((card) => {
      let frame = 0;
      card.addEventListener('pointermove', (e) => {
        if (frame) return;
        frame = requestAnimationFrame(() => {
          frame = 0;
          const r = card.getBoundingClientRect();
          const px = (e.clientX - r.left) / r.width;
          const py = (e.clientY - r.top) / r.height;
          card.style.setProperty('--mx', `${px * 100}%`);
          card.style.setProperty('--my', `${py * 100}%`);
          card.style.setProperty('--hue', Math.round(px * 120 + 10));
          card.style.transform = `perspective(800px) rotateX(${(0.5 - py) * 8}deg) rotateY(${(px - 0.5) * 10}deg) translateZ(0)`;
          card.classList.add('is-holo');
        });
      });
      card.addEventListener('pointerleave', () => {
        cancelAnimationFrame(frame);
        frame = 0;
        card.classList.remove('is-holo');
        card.style.transform = '';
      });
    });
  }
})();
