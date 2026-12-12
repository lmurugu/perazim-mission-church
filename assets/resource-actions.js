/* Share only public item links. Emoji reactions are personal, not votes. */
(() => {
  'use strict';
  const canonical = document.querySelector('link[rel="canonical"]');
  if (!canonical) return;
  const page = new URL(canonical.href);
  page.search = '';
  page.hash = '';
  if (page.protocol !== 'https:') return;

  const sheet = document.createElement('link');
  sheet.rel = 'stylesheet';
  sheet.href = new URL('resource-actions.css?v=1', document.currentScript.src).href;
  document.head.append(sheet);

  const reactions = {
    riddles: [['🧠', 'Challenging'], ['💡', 'Clever'], ['🏆', 'Favourite']],
    hymns: [['❤️', 'Love this'], ['🙏', 'Uplifting'], ['🎶', 'Sing again']],
    jokes: [['😂', 'Made me laugh'], ['😄', 'Made me smile'], ['👏', 'Clever']],
    stories: [['❤️', 'Love this'], ['🙏', 'Encouraging'], ['💭', 'Made me think']],
    facts: [['💡', 'Learned something'], ['🤯', 'Surprised me'], ['🌍', 'Worth sharing']]
  };
  const labels = { riddles: 'Bible riddle', hymns: 'Hymn', jokes: 'Christian joke', stories: 'Christian short story', facts: 'Mind-blowing fact' };
  const notes = { riddles: 'Try this Bible riddle:', hymns: 'Sing along:', jokes: 'Read this Christian joke:', stories: 'Read this short story:', facts: 'Explore this fact:' };
  const temporary = new Map();

  function button(emoji, label, iconOnly = false) {
    const b = document.createElement('button');
    b.type = 'button';
    const icon = document.createElement('span');
    icon.setAttribute('aria-hidden', 'true');
    icon.textContent = emoji;
    b.append(icon);
    if (iconOnly) {
      b.setAttribute('aria-label', label);
      b.title = label;
    } else {
      b.append(' ' + label);
    }
    return b;
  }

  function addActions(host, kind, title, url, landmark = host) {
    if (!title || landmark.dataset.resourceActions === 'ready') return;
    landmark.dataset.resourceActions = 'ready';
    const bar = document.createElement('div');
    bar.className = 'resource-actions';
    bar.setAttribute('role', 'group');
    bar.setAttribute('aria-label', labels[kind] + ' sharing and personal reactions');

    const share = button('↗', 'Share');
    const copy = button('🔗', 'Copy link');
    const choices = document.createElement('div');
    choices.className = 'resource-reactions';
    choices.setAttribute('role', 'group');
    choices.setAttribute('aria-label', 'Personal emoji reaction (only on this browser)');
    const status = document.createElement('div');
    status.className = 'resource-action-status';
    status.setAttribute('role', 'status');
    const manual = document.createElement('input');
    manual.className = 'resource-manual-link';
    manual.hidden = true;
    manual.readOnly = true;
    manual.setAttribute('aria-label', 'Select and copy this link');
    manual.value = url.href;

    async function copyLink() {
      try {
        await navigator.clipboard.writeText(url.href);
        manual.hidden = true;
        status.textContent = 'Link copied.';
      } catch (_) {
        manual.hidden = false;
        manual.focus();
        manual.select();
        status.textContent = 'Copy the selected link.';
      }
    }
    copy.addEventListener('click', copyLink);
    share.addEventListener('click', async () => {
      if (!navigator.share) return copyLink();
      try {
        await navigator.share({
          title: kind === 'hymns' ? title + ' | Perazim' : labels[kind] + ' | Perazim',
          text: notes[kind] + ' ' + title,
          url: url.href
        });
      } catch (error) {
        if (error.name !== 'AbortError') await copyLink();
      }
    });

    const key = 'perazim:resource-reaction:v1:' + url.pathname + url.hash;
    function selected() {
      if (temporary.has(key)) return temporary.get(key);
      try { return localStorage.getItem(key) || ''; } catch (_) { return ''; }
    }
    const chips = reactions[kind].map(([emoji, label], index) => {
      const chip = button(emoji, label, true);
      const value = String(index);
      chip.addEventListener('click', () => {
        const next = selected() === value ? '' : value;
        let persistent = true;
        try {
          if (next) localStorage.setItem(key, next);
          else localStorage.removeItem(key);
          temporary.delete(key);
        } catch (_) {
          temporary.set(key, next);
          persistent = false;
        }
        paint();
        status.textContent = next ? (persistent ? label + ' · saved in this browser.' : label + ' · saved for this visit.') : 'Reaction removed.';
      });
      return chip;
    });
    function paint() {
      const choice = selected();
      chips.forEach((chip, index) => chip.setAttribute('aria-pressed', String(choice === String(index))));
    }
    paint();
    choices.append(...chips);
    bar.append(share, copy, choices, status, manual);
    host.append(bar);
  }

  const heading = document.querySelector('.lyric-heading');
  if (heading) {
    addActions(heading, 'hymns', heading.querySelector('h1')?.textContent.trim(), page);
    return;
  }

  const lib = document.querySelector('[data-resource-library]');
  const kind = lib?.dataset.resourceLibrary;
  if (!reactions[kind]) return;
  const cards = lib.querySelectorAll('[data-resource-card][id]');

  function itemActions(card, host = card) {
    const details = card.matches('details');
    const isSankey = card.matches('li[data-library-number]');
    const title = (isSankey ? card.querySelector('a') : card.querySelector('.feed-title'))?.textContent.trim();
    const url = new URL(page);
    url.hash = card.id;
    if (kind === 'hymns') {
      const detailLink = isSankey ? card.querySelector('a.sankey-local-link') :
        card.querySelector('.resource-detail a[href]:not([href^="http"])');
      if (detailLink) {
        const target = new URL(detailLink.getAttribute('href'), page);
        if (target.origin === page.origin && /\/hymns\/[a-z0-9-]+\/$/.test(target.pathname)) {
          url.pathname = target.pathname;
          url.hash = '';
        }
      }
    }
    addActions(host, kind, title, url, details || isSankey ? host : card);
  }

  function openSharedCard() {
    let id;
    try { id = decodeURIComponent(location.hash.slice(1)); } catch (_) { return; }
    if (!id) return;
    const card = document.getElementById(id);
    if (!card?.matches('details[data-resource-card]') || !lib.contains(card)) return;
    card.open = true;
    itemActions(card);
  }
  lib.addEventListener('toggle', event => {
    const card = event.target;
    if (card.matches('details[data-resource-card][open]')) itemActions(card);
    else if (card.matches('.resource-index-actions[open]')) itemActions(card.parentElement, card);
  }, true);
  for (const card of cards) {
    if (card.open || card.matches('article')) itemActions(card);
    else if (card.matches('li[data-library-number]')) {
      const disclosure = document.createElement('details');
      disclosure.className = 'resource-index-actions';
      const summary = document.createElement('summary');
      summary.textContent = '↗ Share & react';
      disclosure.append(summary);
      card.append(disclosure);
    }
  }
  openSharedCard();
  window.addEventListener('hashchange', openSharedCard);
})();
