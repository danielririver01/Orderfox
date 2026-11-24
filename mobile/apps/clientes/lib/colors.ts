/** Roles cromáticos exclusivos de GO. No se comparten con Hub, Rider o Control. */
export const colors = {
  canvas: '#FAF9F6',
  surface: '#FFFFFF',
  ink: '#20201E',
  muted: '#686861',
  border: '#E1E0DA',
  neutral: '#F0EFEB',
  action: '#292927',
  onAction: '#FFFFFF',
  link: '#343431',
  accent: '#F2460D',
  accentText: '#B83B13',
  selected: '#FFF3EC',
  placeholder: '#74746D',
  shadow: '#242420',
  rating: '#956200',
  success: '#196B38',
  successSurface: '#EAF5ED',
  successBadge: '#D4EBDC',
  error: '#B42318',
  errorSurface: '#FBECEB',
  warning: '#89560A',
  warningSurface: '#FBF3E4',
  scrim: '#0006',
  promo: '#292927',
} as const;

export const categoryTints = ['#F0EEE9', '#EDF1EC', '#F0EFF2', '#EDF0F1', '#F2F0E9', '#F2EDEE'];

export const goClerkAppearance = {
  variables: {
    colorPrimary: colors.action, colorPrimaryForeground: colors.onAction,
    colorBackground: colors.surface, colorForeground: colors.ink,
    colorMuted: colors.neutral, colorMutedForeground: colors.muted,
    colorInput: colors.surface, colorInputForeground: colors.ink,
    colorBorder: colors.border, colorRing: colors.accentText,
    colorDanger: colors.error, colorSuccess: colors.success, colorWarning: colors.warning,
  },
};
