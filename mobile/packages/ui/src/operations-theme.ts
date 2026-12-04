/** Identidad aprobada el 03-dic-2026. Opt-in: nunca modifica la paleta de GO. */
export const operationsColors = {
  graphite: '#15191e', white: '#ffffff', mist: '#f3f5f7', lime: '#c4f45d',
  muted: '#5d6772', line: '#e2e6ea', onDark: '#f5f7f9', mutedDark: '#a7b0ba',
  panel: '#f3f6ee', green: '#526b2b',
} as const;

export const operationsType = { regular: 'Operations Jakarta', bold: 'Operations Jakarta Bold' } as const;

export function operationsAppearance(dark = false) {
  const c = operationsColors;
  return {
    canvas: dark ? c.graphite : c.white, ink: dark ? c.onDark : c.graphite,
    muted: dark ? c.mutedDark : c.muted, accentText: dark ? c.lime : c.green,
    action: c.lime, onAction: c.graphite, link: dark ? c.lime : c.green,
  };
}
