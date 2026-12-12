/* A locally rotating reading pack. No visitor data is stored or sent. */
(() => {
  const table = document.querySelector('[data-family-table]');
  if (!table) return;
  const packs = [...table.querySelectorAll('[data-table-pack]')];
  if (!packs.length) return;
  const next = table.querySelector('[data-table-next]');
  const share = table.querySelector('[data-table-share]');
  const status = table.querySelector('[data-table-status]');
  const locationUrl = new URL(location.href);
  const requested = packs.findIndex(p => p.dataset.tablePack === locationUrl.searchParams.get('table'));
  const weeks = Math.floor((Date.now() + 3 * 3600000 - Date.UTC(2026, 11, 13)) / (7 * 86400000));
  let index = requested < 0 ? ((weeks % packs.length) + packs.length) % packs.length : requested;
  function show() { packs.forEach((pack, i) => { pack.hidden = i !== index; }); }
  function urlForPack() {
    const url = new URL(location.pathname, location.origin);
    url.searchParams.set('table', packs[index].dataset.tablePack);
    url.hash = table.id;
    return url.href;
  }
  show();
  function openRequestedTable() {
    if (location.hash === '#family-table' || requested >= 0) table.open = true;
  }
  openRequestedTable();
  window.addEventListener('hashchange', openRequestedTable);
  table.querySelector('[data-table-actions]').hidden = false;
  next.addEventListener('click', () => {
    index = (index + 1) % packs.length;
    show();
    status.textContent = 'Now showing: ' + packs[index].querySelector('h3').textContent;
  });
  share.addEventListener('click', async () => {
    const url = urlForPack();
    const title = packs[index].querySelector('h3').textContent + ' | Perazim Family Table';
    if (typeof navigator.share === 'function') {
      try { await navigator.share({ title, url }); return; }
      catch (e) { if (e.name === 'AbortError') return; }
    }
    try {
      await navigator.clipboard.writeText(url);
      status.textContent = 'Link copied.';
    } catch (_) {
      const link = document.createElement('a');
      link.href = url;
      link.textContent = 'Open this set’s link';
      status.replaceChildren(link);
    }
  });
})();
