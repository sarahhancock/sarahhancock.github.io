document.documentElement.classList.add('has-js');
// Keep explicit index links working while showing the canonical directory URL.
if (location.pathname.endsWith('/index.html')) {
  history.replaceState(null, '', location.pathname.slice(0, -10) + location.search + location.hash);
}
for (const [buttonSelector, navSelector] of [['.menu-toggle', '#site-nav'], ['.home-menu-toggle', '#nav']]) {
  const toggle = document.querySelector(buttonSelector);
  const nav = document.querySelector(navSelector);
  if (!toggle || !nav) continue;
  toggle.hidden = false;
  const setOpen = open => {
    toggle.setAttribute('aria-expanded', String(open));
    toggle.setAttribute('aria-label', open ? 'Close navigation' : 'Open navigation');
    nav.classList.toggle('is-open', open);
  };
  toggle.addEventListener('click', () => {
    setOpen(toggle.getAttribute('aria-expanded') !== 'true');
  });
  nav.addEventListener('click', event => {
    if (event.target.closest('a')) setOpen(false);
  });
  document.addEventListener('click', event => {
    if (!nav.contains(event.target) && !toggle.contains(event.target)) setOpen(false);
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && toggle.getAttribute('aria-expanded') === 'true') {
      setOpen(false);
      toggle.focus();
    }
  });
}

const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
for (const video of document.querySelectorAll('video[data-autoplay]')) {
  const updatePlayback = () => {
    video.muted = true;
    video.autoplay = !reducedMotion.matches;
    if (reducedMotion.matches) {
      video.pause();
    } else {
      // Native controls remain available if the browser blocks autoplay.
      video.play().catch(() => {});
    }
  };
  updatePlayback();
  reducedMotion.addEventListener('change', updatePlayback);
}

// Preserve links shared when the site was a single page.
function routeLegacySection() {
  if (location.pathname !== '/') return;
  const legacyPages = {
    '#research': '/research/',
    '#publications': '/publications/',
    '#presentations': '/presentations/'
  };
  if (legacyPages[location.hash]) location.replace(legacyPages[location.hash] + location.search);
}
routeLegacySection();
window.addEventListener('hashchange', routeLegacySection);
