(() => {
  'use strict';
  const root = document.getElementById('benchmarks-section');
  if (!root) return;
  const one = selector => root.querySelector(selector);
  const all = selector => Array.from(root.querySelectorAll(selector));
  const areaButtons = all('[data-area]');
  const search = one('#bench-search');
  const toggle63 = one('#bench-63');
  const reset = one('#bench-reset');
  const methods = one('#bench-methods');
  const status = one('#bench-status');
  const empty = one('#bench-empty');
  const normalize = value => value.toLowerCase().normalize('NFKD')
    .replace(/[\u0300-\u036f]/g, '').replace(/[-_\u2010-\u2015]/g, ' ')
    .replace(/\bgpt\s*(?=\d)/g, 'gpt ').replace(/\s+/g, ' ').trim();
  const groups = all('.bench-group').map(element => ({
    element,
    slug: element.dataset.section,
    count: element.querySelector('.bench-count'),
    rows: Array.from(element.querySelectorAll('tbody tr'), row => ({
      row,
      match63: row.dataset.gpt63 === '1',
      method: row.querySelector('.bench-method'),
      text: normalize(Array.from(row.cells).map(cell => cell.textContent).join(' ')),
      setup: normalize(row.querySelector('.bench-method div').textContent),
    })),
  }));
  let area = 'all';
  let gpt63 = false;
  let full = false;
  let total = 0;
  groups.forEach(g => { total += g.rows.length; });

  function benchmarkHash() {
    const params = new URLSearchParams();
    if (gpt63) params.set('model', 'gpt-6.3');
    if (area !== 'all') params.set('area', area);
    if (search.value.trim()) params.set('q', search.value.trim());
    return params.toString() ? '#benchmarks?' + params : '#view-stats';
  }
  function updateUrl() {
    const hash = benchmarkHash();
    if (location.hash !== hash) history.replaceState(history.state, '', hash);
  }

  function apply(updateAddress) {
    const words = normalize(search.value).split(' ').filter(Boolean);
    let hits = 0;
    let anyArea = 0;
    const counts = {};
    groups.forEach(group => {
      let found = 0;
      const inArea = area === 'all' || area === group.slug;
      group.rows.forEach(item => {
        const matches = (!gpt63 || item.match63) && words.every(w => item.text.includes(w));
        item.row.hidden = !matches || !inArea;
        if (matches) found += 1;
        item.method.open = full || words.some(w => item.setup.includes(w));
      });
      group.count.textContent = found;
      counts[group.slug] = found;
      anyArea += found;
      group.element.hidden = !found || !inArea;
      if (inArea) hits += found;
    });
    areaButtons.forEach(button => {
      const slug = button.dataset.area;
      button.setAttribute('aria-pressed', String(slug === area));
      button.querySelector('b').textContent = slug === 'all' ? anyArea : counts[slug];
    });
    toggle63.setAttribute('aria-pressed', String(gpt63));
    methods.setAttribute('aria-pressed', String(full));
    methods.textContent = full ? 'Hide test setups' : 'Show all test setups';
    status.textContent = (hits === total ? total : hits + ' of ' + total) + ' evaluations';
    reset.hidden = !gpt63 && !words.length && area === 'all';
    empty.hidden = hits > 0;
    methods.hidden = !hits;
    if (updateAddress) updateUrl();
  }
  function restore(hash) {
    const params = new URLSearchParams(hash.includes('?') ? hash.slice(hash.indexOf('?') + 1) : '');
    area = groups.some(g => g.slug === params.get('area')) ? params.get('area') : 'all';
    gpt63 = params.get('model') === 'gpt-6.3';
    search.value = params.get('q') || '';
    full = false;
    apply(false);
  }
  areaButtons.forEach(button => button.addEventListener('click', () => {
    area = button.dataset.area;
    apply(true);
  }));
  toggle63.addEventListener('click', () => { gpt63 = !gpt63; apply(true); });
  methods.addEventListener('click', () => {
    full = !full;
    groups.forEach(g => g.rows.forEach(item => { item.method.open = full; }));
    methods.setAttribute('aria-pressed', String(full));
    methods.textContent = full ? 'Hide test setups' : 'Show all test setups';
  });
  function clear() {
    restore('');
    updateUrl();
    search.focus({preventScroll: true});
  }
  reset.addEventListener('click', clear);
  one('#bench-show-all').addEventListener('click', clear);
  search.addEventListener('input', () => apply(true));
  window.applyBenchmarkLocation = restore;
  window.benchmarkHash = benchmarkHash;
  restore(location.hash.startsWith('#benchmarks?') ? location.hash : '');
})();
