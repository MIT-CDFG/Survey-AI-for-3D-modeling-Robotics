// The archive stores the case title and Markdown notes together for search.
// Reuse this text so follow-up experiments retain their own attribution.
(() => {
  'use strict';
  const notes = document.querySelector('#lightbox-notes');
  const body = notes.querySelector('p');

  function appendNotes(text) {
    const links = /\[([^\]\n]+)\]\(((?:https?:\/\/|#)(?:[^\s()<>]|\([^()\s]*\))+)\)/g;
    let start = 0;
    for (const match of text.matchAll(links)) {
      body.append(text.slice(start, match.index));
      const [, label, href] = match;
      if (href.startsWith('#') && !/^#(?:case-[a-z]\d+|benchmarks|view-(?:stats|gallery))$/i.test(href)) {
        body.append(label);
      } else {
        const a = document.createElement('a');
        a.textContent = label;
        a.href = href;
        a.target = '_blank';
        a.rel = 'noopener noreferrer';
        body.append(a);
      }
      start = match.index + match[0].length;
    }
    body.append(text.slice(start));
  }

  window.setCaseNotes = (id, title) => {
    notes.open = false;
    notes.hidden = true;
    body.replaceChildren();
    if (!/^[A-Z]\d+$/.test(id)) return;
    const card = document.querySelector('.gallery-tile[data-id="' + id + '"]');
    const raw = card?.dataset.desc || '';
    const text = (raw.startsWith(title + ' ') ? raw.slice(title.length + 1) : raw).trim();
    if (!text || text === title) return;
    appendNotes(text.replaceAll('&#124;', '|').replaceAll('&amp;', '&'));
    notes.hidden = false;
  };
  notes.addEventListener('toggle', () => {
    if (notes.open) notes.scrollIntoView({block: 'nearest'});
  });
})();
