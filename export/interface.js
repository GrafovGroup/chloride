/* Offline interactions for the preserved bilingual layouts. The generated
   navigation.<lang>.js contains the editable menu and hero product values. */
(() => {
  'use strict';
  const header = document.querySelector('header');
  const nav = header.querySelector('nav');
  const mobileButton = header.querySelector('button[aria-label="Menu"]');
  const switchLink = mobileButton.previousElementSibling;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;

  function element(parent, tag, className, style, text) {
    const item = document.createElement(tag);
    if (className) item.className = className;
    if (style) item.style.cssText = style;
    if (text) item.textContent = text;
    parent.appendChild(item);
    return item;
  }

  function link(parent, href, className, style, text) {
    const anchor = element(parent, 'a', className, style, text);
    anchor.setAttribute('href', href);
    return anchor;
  }

  function thumbnail(parent, item, mobile, small) {
    const width = mobile ? 40 : small ? 52 : 64;
    const height = mobile ? 28 : small ? 38 : 44;
    const cell = element(parent, 'span', '',
      `position:relative;width:${width}px;height:${height}px;flex-shrink:0;border-radius:3px;overflow:hidden;` +
      (mobile ? '' : 'background:var(--navy-600)'));
    const img = element(cell, 'img', '', 'position:absolute;height:100%;width:100%;inset:0;object-fit:cover;color:transparent');
    img.alt = item.alt || item.name;
    img.loading = 'lazy';
    img.decoding = 'async';
    img.sizes = mobile ? '40px' : '64px';
    img.srcset = navigation.widths.map(w => `/resized/${w}${item.image} ${w}w`).join(', ');
    img.src = '/resized/3840' + item.image;
  }

  function desktopPanel(button, group) {
    const panel = element(button.parentElement, 'div', 'hidden lg:block',
      'position:absolute;top:100%;left:0;right:0;background:var(--navy-800);border-top:1px solid var(--navy-border);border-bottom:1px solid var(--navy-border);box-shadow:0 18px 40px -22px rgba(0,0,0,.6)');
    panel.id = button.getAttribute('aria-controls');
    const inner = element(panel, 'div', 'mx-auto', 'max-width:1180px;padding:24px 40px 28px');
    const row = element(inner, 'div', 'flex items-center justify-between', 'margin-bottom:16px');
    element(row, 'span', 'eyebrow', 'color:var(--accent)', group.label);
    link(row, group.hub, 'font-mono-tech', 'font-size:12px;color:#cdd9e8;text-transform:uppercase;letter-spacing:.08em', navigation.viewAll + ' →');
    const grid = element(inner, 'div', 'grid gap-3', `grid-template-columns:repeat(${group.columns},minmax(0,1fr))`);
    for (const item of group.items) {
      const anchor = link(grid, item.href, 'chl-mega-item flex gap-3 items-center', 'padding:8px;border-radius:4px');
      thumbnail(anchor, item, false, group.key === 'guides');
      const title = element(anchor, 'span', '', 'min-width:0');
      const name = element(title, 'span', 'font-display block', 'color:#fff;font-weight:700;font-size:14px;line-height:1.2', item.name);
      if (item.sub && group.key === 'products') {
        element(name, 'span', 'font-mono-tech', 'color:var(--accent);font-size:11px;margin-left:6px', item.sub);
      } else if (item.sub) {
        element(title, 'span', '', 'color:var(--text-on-dark-2);font-size:11px;line-height:1.35;display:block;margin-top:2px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap', item.sub);
      }
    }
    return panel;
  }

  let expanded = null;
  function closeDesktop() {
    if (!expanded) return;
    const { button, panel } = expanded;
    panel.remove();
    button.setAttribute('aria-expanded', 'false');
    button.style.color = button.previousElementSibling.style.color = '#cdd9e8';
    expanded = null;
  }
  for (const group of navigation.groups) {
    const button = nav.querySelector(`button[aria-controls="chl-mega-${group.key}"]`);
    const open = () => {
      if (expanded?.button === button) return;
      closeDesktop();
      button.setAttribute('aria-expanded', 'true');
      button.style.color = button.previousElementSibling.style.color = 'var(--accent)';
      expanded = { button, panel: desktopPanel(button, group) };
    };
    button.parentElement.addEventListener('mouseenter', open);
    button.parentElement.addEventListener('focusin', () => {
      if (expanded && expanded.button !== button) closeDesktop();
    });
    button.addEventListener('click', () => expanded?.button === button ? closeDesktop() : open());
  }
  for (const anchor of [...nav.querySelectorAll(':scope > a'), header.querySelector('nav + div > a')]) {
    anchor.addEventListener('mouseenter', closeDesktop);
    anchor.addEventListener('focus', closeDesktop);
  }
  header.addEventListener('mouseleave', closeDesktop);
  header.addEventListener('focusout', event => {
    if (!header.contains(event.relatedTarget)) closeDesktop();
  });

  let mobile = null;
  let openGroup = null;
  function toggleMobile() {
    if (mobile) {
      mobile.remove();
      mobile = null;
      mobileButton.setAttribute('aria-expanded', 'false');
      return;
    }
    closeDesktop();
    mobileButton.setAttribute('aria-expanded', 'true');
    mobile = element(header, 'div', 'lg:hidden',
      'background:var(--navy-800);border-top:1px solid var(--navy-border);padding:8px 24px 16px;max-height:80vh;overflow-y:auto');
    mobile.id = 'mobile-menu';
    for (const group of navigation.groups) {
      const section = element(mobile, 'div', '', 'border-bottom:1px solid var(--navy-border)');
      const button = element(section, 'button', 'flex w-full items-center justify-between font-mono-tech',
        'color:#cdd9e8;text-transform:uppercase;font-size:13px;padding:12px 0', group.label);
      const symbol = element(button, 'span', '', 'color:var(--accent)', '+');
      const show = () => {
        const pane = element(section, 'div', '', 'padding-bottom:10px');
        button.setAttribute('aria-expanded', 'true');
        symbol.textContent = '–';
        link(pane, group.hub, 'block py-2 font-mono-tech', 'color:var(--accent);font-size:12px', navigation.viewAll + ' →');
        for (const item of group.items) {
          const anchor = link(pane, item.href, 'flex items-center gap-3 py-2');
          thumbnail(anchor, item, true, false);
          element(anchor, 'span', '', 'color:#fff;font-size:14px', item.name);
        }
      };
      button.setAttribute('aria-expanded', 'false');
      if (openGroup === group.key) show();
      button.addEventListener('click', () => {
        const previous = mobile.querySelector('button[aria-expanded=true]');
        if (previous) {
          previous.nextElementSibling.remove();
          previous.setAttribute('aria-expanded', 'false');
          previous.lastElementChild.textContent = '+';
        }
        openGroup = previous === button ? null : group.key;
        if (openGroup) show();
      });
    }
    for (const anchor of nav.querySelectorAll(':scope > a')) {
      link(mobile, anchor.getAttribute('href'), 'block font-mono-tech',
        'color:#cdd9e8;text-transform:uppercase;font-size:13px;padding:12px 0;border-bottom:1px solid var(--navy-border)', anchor.textContent);
    }
    const actions = element(mobile, 'div', 'flex gap-4 pt-3');
    link(actions, switchLink.getAttribute('href'), 'font-mono-tech', 'color:var(--accent);font-size:13px',
      document.documentElement.lang === 'en-CA' ? 'FR' : 'EN');
    link(actions, navigation.quote, 'btn-accent font-mono-tech', 'padding:8px 14px;font-size:12px;border-radius:3px', navigation.quoteLabel);
  }
  mobileButton.setAttribute('aria-controls', 'mobile-menu');
  mobileButton.setAttribute('aria-expanded', 'false');
  mobileButton.addEventListener('click', toggleMobile);
  document.addEventListener('keydown', event => {
    if (event.key !== 'Escape') return;
    if (expanded) {
      const button = expanded.button;
      if (button.parentElement.contains(document.activeElement)) button.focus();
      closeDesktop();
    }
    if (mobile) {
      toggleMobile();
      mobileButton.focus();
    }
  });

  // FAQ answers are present in the static page. Keep one open per group.
  for (const button of document.querySelectorAll('main button[aria-controls]')) {
    const setOpen = (target, open) => {
      const panel = document.getElementById(target.getAttribute('aria-controls'));
      target.setAttribute('aria-expanded', String(open));
      target.lastElementChild.textContent = open ? '–' : '+';
      panel.style.maxHeight = open ? '600px' : '0px';
      panel.style.padding = open ? '0 0 20px' : '0';
    };
    button.addEventListener('click', () => {
      const previous = button.parentElement.parentElement.querySelector('button[aria-expanded=true]');
      if (previous) setOpen(previous, false);
      if (previous !== button) setOpen(button, true);
    });
  }

  const options = [...document.querySelectorAll('button[data-product]')];
  for (const button of options) {
    button.addEventListener('click', () => {
      const slug = button.dataset.product;
      const product = navigation.groups.find(group => group.key === 'products').items.find(item => item.slug === slug);
      for (const option of options) {
        option.classList.toggle('on', option === button);
        option.setAttribute('aria-pressed', String(option === button));
      }
      document.querySelector('.hq-spec').textContent = product.spec;
      document.querySelector('.hq-cta').href = navigation.quote + '?product=' + encodeURIComponent(slug) + '#quote-form';
    });
  }

  const bar = document.querySelector('footer + div');
  const links = [...document.querySelectorAll('a[href$="/request-a-quote"], a[href$="/demander-une-soumission"], a[href$="/contact"], [data-inpage-cta]')]
    .filter(link => !header.contains(link) && !bar.contains(link));
  const visible = new Set();
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (entry.isIntersecting) visible.add(entry.target);
      else visible.delete(entry.target);
    }
    const hide = visible.size > 0;
    bar.className = hide ? 'md:hidden translate-y-full opacity-0 pointer-events-none' : 'md:hidden translate-y-0 opacity-100';
    bar.inert = hide;
  });
  links.forEach(link => observer.observe(link));
  if (!links.length) bar.className = 'md:hidden translate-y-0 opacity-100';

  // Reveal cards on first view and accent the nearest card on narrow screens.
  const cards = [...document.querySelectorAll('.card-hover')];
  if (!reduced) {
    const reveal = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (entry.isIntersecting) {
          entry.target.classList.add('chl-in');
          reveal.unobserve(entry.target);
        }
      }
    }, { threshold: .12, rootMargin: '0px 0px -8% 0px' });
    for (const card of cards) {
      card.classList.add('chl-reveal');
      reveal.observe(card);
    }
  }
  let pending = false;
  function highlight() {
    pending = false;
    let closest = null;
    let minDistance = Infinity;
    if (matchMedia('(max-width: 768px)').matches) {
      for (const card of cards) {
        const rect = card.getBoundingClientRect();
        if (rect.bottom < 80 || rect.top > innerHeight - 80) continue;
        const distance = Math.abs((rect.top + rect.bottom - innerHeight) / 2);
        if (distance < minDistance) {
          minDistance = distance;
          closest = card;
        }
      }
    }
    cards.forEach(card => card.classList.toggle('chl-card-active', card === closest));
  }
  function schedule() {
    if (pending) return;
    pending = true;
    requestAnimationFrame(highlight);
  }
  addEventListener('scroll', schedule, { passive: true });
  addEventListener('resize', schedule, { passive: true });
  document.fonts.ready.then(schedule);
  highlight();
})();
