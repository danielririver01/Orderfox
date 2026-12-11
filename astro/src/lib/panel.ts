/** Teclado para paneles desplazables. Los cerrados nunca reciben foco. */
export function createPanel(panel: HTMLElement | null, onEscape: () => void) {
  let returnFocus: HTMLElement | null = null;
  function open(target?: HTMLElement | null, remember = true): void {
    if (!panel) return;
    if (remember) returnFocus = document.activeElement as HTMLElement | null;
    panel.inert = false;
    panel.classList.remove('translate-x-full');
    (target || panel.querySelector<HTMLElement>('button, input, a[href]'))?.focus();
  }
  function close(restore = true): void {
    if (!panel) return;
    panel.inert = true;
    panel.classList.add('translate-x-full');
    if (restore && returnFocus?.isConnected) returnFocus.focus();
  }
  document.addEventListener('keydown', (event) => {
    if (!panel || panel.inert || !panel.contains(document.activeElement)) return;
    if (event.key === 'Escape') {
      event.preventDefault();
      onEscape();
    } else if (event.key === 'Tab') {
      const controls = Array.from(panel.querySelectorAll<HTMLElement>(
        'a[href], button:not([disabled]), input:not([disabled]):not([type="hidden"]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
      )).filter(el => el.getClientRects().length > 0);
      if (!controls.length) return;
      const first = controls[0], last = controls[controls.length - 1];
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
      else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
    }
  });
  return { open, close };
}

/** Variante para diálogos centrados que usan las clases hidden y translate-y. */
export function createModal(panel: HTMLElement | null, onEscape: () => void) {
  const focus = createPanel(panel, onEscape);
  return {
    open(target?: HTMLElement | null): void {
      panel?.classList.remove('hidden', 'translate-y-8');
      focus.open(target);
    },
    close(restore = true): void {
      focus.close(restore);
      panel?.classList.add('hidden', 'translate-y-8');
    },
  };
}
