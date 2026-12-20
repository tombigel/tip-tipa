// English pages are the entry points. Explicit Hebrew URLs stay in Hebrew.
(() => {
  const key = 'tip-tipa-language';
  const url = new URL(location.href);
  const english = document.documentElement.lang === 'en';
  const forced = url.searchParams.get('lang') === 'en';
  let saved;
  try {
    saved = localStorage.getItem(key);
  } catch { /* Storage can be disabled. */ }

  const systemHebrew = /^(he|iw)(-|$)/i.test(navigator.language);
  const useHebrew = saved ? saved === 'he' : systemHebrew;
  if (english && !forced && useHebrew) {
    const target = new URL(document.querySelector('link[hreflang="he"]').href);
    target.search = url.search;
    target.hash = url.hash;
    location.replace(target);
    return;
  }

  document.addEventListener('DOMContentLoaded', () => {
    const toggle = document.querySelector('.language');
    toggle.addEventListener('click', () => {
      try {
        localStorage.setItem(key, toggle.hreflang);
      } catch { /* Explicit language links still work. */ }
    });

    // Keep English navigation working even when storage is blocked.
    if (!english || forced) {
      for (const link of document.querySelectorAll('a[href]')) {
        const href = link.getAttribute('href');
        if (link !== toggle && !/^(index|specimen)\.html(\?|$)/.test(href)) continue;
        if (english && link === toggle) continue;
        const dest = new URL(href, location.href);
        dest.searchParams.set('lang', 'en');
        link.setAttribute('href', dest.href);
      }
    }
  });
})();
