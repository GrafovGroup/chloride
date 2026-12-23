/* The content, links, accordions and catalogue work without JavaScript. */
(() => {
  'use strict';
  const fr = document.documentElement.lang.startsWith('fr');
  const $ = (selector, root = document) => root.querySelector(selector);
  const all = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const nav = $('#site-nav');
  const toggle = $('.menu-toggle');
  const groups = all('.nav-group');
  function collapse(except) {
    groups.forEach((group) => {
      if (group !== except) group.open = false;
    });
  }
  function menu(expand) {
    nav.classList.toggle('expanded', expand);
    toggle.setAttribute('aria-expanded', String(expand));
    if (!expand) collapse();
  }
  toggle.addEventListener('click', () => {
    const expand = !nav.classList.contains('expanded');
    menu(expand);
    if (expand) $('.nav-main', nav).focus({ preventScroll: true });
  });
  groups.forEach((group) =>
    group.addEventListener('toggle', () => {
      if (group.open) collapse(group);
    }),
  );
  document.addEventListener('click', (e) => {
    if (e.target.closest('a') || (!nav.contains(e.target) && !toggle.contains(e.target)))
      menu(false);
  });
  document.addEventListener('focusin', (e) => {
    if (!nav.contains(e.target) && !toggle.contains(e.target)) menu(false);
    else if (nav.contains(e.target)) collapse(e.target.closest('details'));
  });
  document.addEventListener('keydown', (e) => {
    if (e.key !== 'Escape') return;
    const open = $('.nav-group[open]');
    if (open) {
      open.open = false;
      $('summary', open).focus();
    } else if (nav.classList.contains('expanded')) {
      menu(false);
      toggle.focus();
    }
  });
  matchMedia('(max-width:1020px)').addEventListener('change', () => menu(false));
  // No timers. Visitors choose the image and the text never jumps with it.
  const slides = $('.slides');
  if (slides) {
    const scenes = all('.scenes .scene');
    let position = 0;
    slides.hidden = false;
    for (const button of all('button', slides)) {
      button.onclick = () => {
        scenes[position].hidden = true;
        position = (position + Number(button.dataset.step) + scenes.length) % scenes.length;
        scenes[position].hidden = false;
        scenes[position].classList.add('enter');
        const current = String(position + 1).padStart(2, '0');
        $('.counter b').textContent = current;
        $('.counter').setAttribute(
          'aria-label',
          current + ' / ' + scenes.length + ' · ' + $('img', scenes[position]).alt,
        );
        $('.counter').style.setProperty('--slide', position * 100 + '%');
      };
    }
  }
  const filters = $('.filters');
  if (filters) {
    const compare = $('.compare');
    const grid = $('.cards');
    const table = $('#comparison');
    const select = $('select', filters);
    const status = $('#matches');
    function update(showTable, remember = true) {
      const key = select.value;
      grid.hidden = showTable;
      table.hidden = !showTable;
      compare.setAttribute('aria-expanded', String(showTable));
      $('span', compare).textContent = showTable ? compare.dataset.grid : compare.dataset.compare;
      for (const item of all('[data-uses]')) {
        item.hidden = key !== 'all' && !item.dataset.uses.split(' ').includes(key);
      }
      const count = all('.card:not([hidden])', grid).length;
      status.textContent = count + (fr ? ' produits' : ' products');
      if (remember) history.replaceState({ ...history.state, key, showTable }, '');
    }
    function restore() {
      const state = history.state || {};
      if (Array.from(select.options).some((opt) => opt.value === state.key))
        select.value = state.key;
      update(Boolean(state.showTable), false);
    }
    filters.hidden = false;
    select.onchange = () => update(!table.hidden);
    compare.onclick = () => update(table.hidden);
    restore();
    window.addEventListener('pageshow', restore);
    window.addEventListener('popstate', restore);
  }
  const search = $('.search');
  if (search) {
    search.hidden = false;
    const field = $('input', search);
    const fold = (text) =>
      text
        .normalize('NFD')
        .replace(/[\u0300-\u036f]/g, '')
        .toLowerCase()
        .replace(/[^a-z0-9]/g, '');
    const regions = all('[data-region]');
    const filter = () => {
      const query = fold(field.value);
      let count = 0;
      for (const region of regions) {
        const match = fold($('h2', region).textContent).includes(query);
        const cities = all('a', region);
        cities.forEach((link) => {
          link.hidden = !match && !fold(link.textContent).includes(query);
          if (!link.hidden) count++;
        });
        region.hidden = cities.every((link) => link.hidden);
      }
      $('.city-result').textContent = !query
        ? ''
        : count
          ? count + (fr ? (count === 1 ? ' ville' : ' villes') : count === 1 ? ' city' : ' cities')
          : fr
            ? 'Aucun résultat. Vérifiez le nom ou contactez-nous pour une autre destination.'
            : 'No matches. Check the spelling or ask about another destination.';
    };
    field.oninput = filter;
    window.addEventListener('pageshow', filter);
  }

  // A city is supplied only after a deliberate selection. It never goes into the URL.
  document.addEventListener('click', (e) => {
    const link = e.target.closest('[data-city]');
    if (!link || e.metaKey || e.ctrlKey || e.shiftKey) return;
    try {
      sessionStorage.setItem(
        'chloride.city',
        JSON.stringify({
          city: link.dataset.city,
          path: link.pathname,
          until: Date.now() + 60000,
        }),
      );
    } catch {
      /* Storage disabled. The destination field remains editable. */
    }
  });
})();
