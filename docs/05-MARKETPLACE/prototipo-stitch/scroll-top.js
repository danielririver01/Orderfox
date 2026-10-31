(() => {
  const button = document.querySelector('#scroll-top');
  const main = document.querySelector('main');
  if (!button || !main) return;
  const update = () => { button.hidden = window.scrollY < 400; };
  window.addEventListener('scroll', update, { passive: true });
  button.addEventListener('click', () => {
    main.focus({ preventScroll: true });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    window.scrollTo({ top: 0, behavior: reduced ? 'instant' : 'smooth' });
  });
  update();
})();
