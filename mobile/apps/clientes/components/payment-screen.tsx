/**
 * C10 · Pago y resultado — Velzia GO.
 *
 * Composición aprobada (9 dic 2026): lienzo cálido, tarjetas blancas,
 * Plus Jakarta Sans, CTA naranja y total siempre visible. Sin navegación
 * inferior: el flujo de cobro no se abandona a medias.
 */
import { useFonts } from 'expo-font';
import { useRouter } from 'expo-router';
import { ActivityIndicator, Pressable, ScrollView, StatusBar, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { bold, colors } from './discovery-ui';
import { money } from '../lib/cart';
import type { PaymentPhase } from '../lib/payment-flow';
import { usePayment } from '../lib/use-payment';

type IconKind = 'receipt' | 'check' | 'warning' | 'clock' | 'linkOff' | 'shield' | 'open' | 'back' | 'refresh';
type ToneName = 'neutral' | 'loading' | 'warning' | 'success' | 'error';

const tones = {
  neutral: {
    markBg: colors.selected, icon: colors.accent, chipBg: colors.selected, chipText: colors.accentText,
    detail: colors.accentText, primary: colors.accent, glow: colors.accent,
    noticeBg: colors.neutral, noticeText: colors.muted,
  },
  loading: {
    markBg: colors.neutral, icon: colors.muted, chipBg: colors.neutral, chipText: colors.muted,
    detail: colors.muted, primary: colors.ink, glow: 'transparent',
    noticeBg: colors.neutral, noticeText: colors.muted,
  },
  warning: {
    markBg: colors.warningSurface, icon: colors.warning, chipBg: colors.warningSurface, chipText: colors.warning,
    detail: colors.warning, primary: colors.ink, glow: 'transparent',
    noticeBg: colors.warningSurface, noticeText: colors.warning,
  },
  success: {
    markBg: colors.successSurface, icon: colors.success, chipBg: colors.successSurface, chipText: colors.success,
    detail: colors.success, primary: colors.success, glow: colors.success,
    noticeBg: colors.successSurface, noticeText: colors.success,
  },
  error: {
    markBg: colors.errorSurface, icon: colors.error, chipBg: colors.errorSurface, chipText: colors.error,
    detail: colors.error, primary: colors.ink, glow: 'transparent',
    noticeBg: colors.errorSurface, noticeText: colors.error,
  },
} as const;

type Copy = {
  tone: ToneName;
  mark: IconKind;
  chip: string;
  title: string;
  intro: string;
  notice?: string;
  detailIcon: IconKind;
  detailTitle: string;
  detailText: string;
  secondDetail: boolean;
  main: string;
  mainIcon: IconKind;
  hint: string;
  secondary: string;
  totalLabel: string;
};

const COPY: Record<PaymentPhase, Copy> = {
  loading: {
    tone: 'loading', mark: 'clock', chip: 'Preparando', title: 'Preparando tu pago…',
    intro: 'Estamos consultando el estado real de este pedido. No cierres la pantalla.',
    detailIcon: 'shield', detailTitle: 'Esta pantalla no cobra por sí sola.',
    detailText: 'Cada estado se confirma en el servidor.', secondDetail: false,
    main: 'Preparando…', mainIcon: 'clock', hint: 'Puede tardar unos segundos.',
    secondary: 'Volver al carrito', totalLabel: 'Total del pedido',
  },
  ready: {
    tone: 'neutral', mark: 'receipt', chip: 'Por pagar', title: 'Paga tu pedido.',
    intro: 'Te llevaremos a Mercado Pago para completar el pago.',
    detailIcon: 'shield', detailTitle: 'Pago procesado por Mercado Pago.',
    detailText: 'Tus datos de tarjeta se ingresan allá; GO no los guarda.', secondDetail: true,
    main: 'Pagar con Mercado Pago', mainIcon: 'open', hint: 'Se abrirá Mercado Pago en tu navegador.',
    secondary: 'Volver al carrito', totalLabel: 'Total a pagar',
  },
  opening: {
    tone: 'loading', mark: 'clock', chip: 'Abriendo', title: 'Abriendo Mercado Pago…',
    intro: 'Estamos preparando el pago de tu pedido. No cierres esta pantalla.',
    detailIcon: 'shield', detailTitle: 'Pago procesado por Mercado Pago.',
    detailText: 'La apertura del navegador no confirma el pago.', secondDetail: true,
    main: 'Abriendo Mercado Pago…', mainIcon: 'clock', hint: 'Puede tardar unos segundos.',
    secondary: 'Cancelar y volver', totalLabel: 'Total a pagar',
  },
  pending: {
    tone: 'warning', mark: 'clock', chip: 'Pago pendiente', title: 'Tu pago está en revisión.',
    intro: 'Mercado Pago todavía no confirma el pago. Te avisaremos cuando se acredite.',
    notice: 'No vuelvas a pagar: primero consulta el estado de este pedido.',
    detailIcon: 'receipt', detailTitle: 'Pedido {order} en espera.',
    detailText: 'El comercio lo preparará cuando el pago se confirme.', secondDetail: false,
    main: 'Consultar estado', mainIcon: 'refresh', hint: 'Consultar no repite el cobro.',
    secondary: 'Volver a mis pedidos', totalLabel: 'Total a pagar',
  },
  confirmed: {
    tone: 'success', mark: 'check', chip: 'Pago confirmado', title: 'Pago confirmado.',
    intro: 'Tu pedido quedó pagado. El comercio ya puede prepararlo.',
    detailIcon: 'receipt', detailTitle: 'Pago acreditado.',
    detailText: 'Puedes consultar el detalle en el pedido.', secondDetail: false,
    main: 'Ver mi pedido', mainIcon: 'open', hint: 'Abre el seguimiento del pedido.',
    secondary: 'Volver al inicio', totalLabel: 'Total pagado',
  },
  failure: {
    tone: 'error', mark: 'warning', chip: 'No completado', title: 'El pago no se completó.',
    intro: 'Mercado Pago rechazó o canceló el pago. No se realizó ningún cobro.',
    notice: 'Tu pedido sigue sin pagar. Puedes intentarlo otra vez.',
    detailIcon: 'shield', detailTitle: 'No se cobró nada.',
    detailText: 'No se realizó ningún cargo a tu medio de pago.', secondDetail: false,
    main: 'Intentar de nuevo', mainIcon: 'refresh',
    hint: 'Se abrirá Mercado Pago con un intento nuevo.',
    secondary: 'Volver al carrito', totalLabel: 'Total a pagar',
  },
  uncertain: {
    tone: 'warning', mark: 'warning', chip: 'Sin confirmar', title: 'No pudimos confirmar tu pago.',
    intro: 'No sabemos si el cobro se realizó. Consulta el estado antes de intentarlo otra vez.',
    notice: 'No repitas el pago sin consultar: podrías pagar dos veces.',
    detailIcon: 'receipt', detailTitle: 'Tu pedido sigue reservado.',
    detailText: 'Espera la confirmación del servidor.', secondDetail: false,
    main: 'Consultar estado', mainIcon: 'refresh', hint: 'Consultar no repite el cobro.',
    secondary: 'Volver a mis pedidos', totalLabel: 'Total a pagar',
  },
  unavailable: {
    tone: 'error', mark: 'linkOff', chip: 'No disponible', title: 'Este pedido ya no está disponible.',
    intro: 'El pedido expiró o fue cancelado. No se realizó ningún cobro.',
    notice: 'Vuelve al carrito para armar un pedido nuevo.',
    detailIcon: 'receipt', detailTitle: 'No se guardó ningún cobro.',
    detailText: 'Puedes revisar tus pedidos anteriores cuando quieras.', secondDetail: false,
    main: 'Volver al carrito', mainIcon: 'back', hint: 'No se enviará ninguna solicitud de pago.',
    secondary: 'Ver mis pedidos', totalLabel: 'Total del pedido',
  },
  error: {
    tone: 'error', mark: 'warning', chip: 'Sin conexión', title: 'No pudimos cargar el pago.',
    intro: 'Revisa tu conexión e inténtalo otra vez. No se realizó ningún cobro.',
    detailIcon: 'shield', detailTitle: 'No se cobró nada.',
    detailText: 'Volver a consultar no envía ningún cobro.', secondDetail: false,
    main: 'Reintentar', mainIcon: 'refresh', hint: 'Solo se consulta el estado del pedido.',
    secondary: 'Volver al carrito', totalLabel: 'Total del pedido',
  },
};

function Glyph({ kind, color, size = 30 }: { kind: IconKind; color: string; size?: number }) {
  if (kind === 'check') {
    return <Text accessible={false} style={[styles.glyph, { color, fontSize: size, lineHeight: size + 3 }]}>✓</Text>;
  }
  if (kind === 'open') {
    return <Text accessible={false} style={[styles.glyph, { color, fontSize: size * 0.85, lineHeight: size }]}>↗</Text>;
  }
  if (kind === 'back') {
    return <Text accessible={false} style={[styles.glyph, { color, fontSize: size, lineHeight: size }]}>←</Text>;
  }
  if (kind === 'refresh') {
    return <Text accessible={false} style={[styles.glyph, { color, fontSize: size * 0.85, lineHeight: size }]}>↻</Text>;
  }
  if (kind === 'warning') {
    return <View accessible={false} style={[styles.alert, { borderColor: color }]}>
      <Text style={[styles.alertMark, { color }]}>!</Text>
    </View>;
  }
  if (kind === 'clock') {
    return <View accessible={false} style={[styles.clock, { borderColor: color }]}>
      <View style={[styles.clockHour, { backgroundColor: color }]} />
      <View style={[styles.clockMinute, { backgroundColor: color }]} />
    </View>;
  }
  if (kind === 'linkOff') {
    return <Text accessible={false} style={[styles.glyph, { color, fontSize: 30, lineHeight: 33 }]}>⊘</Text>;
  }
  if (kind === 'shield') {
    return <View accessible={false} style={[styles.shield, { borderColor: color }]}>
      <Text style={[styles.shieldCheck, { color }]}>✓</Text>
    </View>;
  }
  return <View accessible={false} style={[styles.receipt, { borderColor: color }]}>
    <View style={[styles.receiptLine, { backgroundColor: color, width: 13 }]} />
    <View style={[styles.receiptLine, { backgroundColor: color, width: 9 }]} />
    <View style={[styles.receiptLine, { backgroundColor: color, width: 13 }]} />
  </View>;
}

export function PaymentScreen({ orderId }: { orderId: number }) {
  useFonts({
    'Plus Jakarta Sans': require('../assets/PlusJakartaSans-Regular.ttf'),
    'Plus Jakarta Sans Bold': require('../assets/PlusJakartaSans-Bold.ttf'),
  });
  const router = useRouter();
  const { payment, order, orderState, pay, retry, consult, reload } = usePayment(orderId);
  const phase: PaymentPhase = orderState === 'ready' ? payment.phase : orderState;
  const copy = COPY[phase];
  const tone = tones[copy.tone];
  const orderNumber = order?.order_number ?? '';
  const busy = phase === 'loading' || phase === 'opening' || payment.checking;
  const disabled = busy;
  const leaveToCart = () => router.replace('/carrito');
  const onBack = () => {
    if (phase === 'confirmed' || phase === 'pending' || phase === 'uncertain') router.replace('/pedidos');
    else leaveToCart();
  };
  const onPrimary = () => {
    switch (phase) {
      case 'ready': void pay(); break;
      case 'pending':
      case 'uncertain': void consult(); break;
      case 'confirmed': router.replace('/pedidos'); break;
      case 'failure': void retry(); break;
      case 'unavailable': leaveToCart(); break;
      case 'error': void reload(); break;
      default: break;
    }
  };
  const onSecondary = () => {
    switch (phase) {
      case 'pending':
      case 'uncertain':
      case 'unavailable': router.replace('/pedidos'); break;
      case 'confirmed': router.replace('/'); break;
      default: leaveToCart();
    }
  };

  return <SafeAreaView edges={['top', 'left', 'right']} style={styles.screen}>
    <StatusBar barStyle="dark-content" />
    <View style={styles.appbar}>
      <Pressable accessibilityRole="button" accessibilityLabel="Volver" onPress={onBack}
        style={({ pressed }) => [styles.back, pressed && styles.pressed]}>
        <Text accessible={false} style={styles.backLabel}>‹</Text>
      </Pressable>
      <View style={styles.appbarCopy}>
        <Text style={styles.eyebrow}>{orderNumber ? `PEDIDO ${orderNumber}` : 'PAGO DEL PEDIDO'}</Text>
        <Text style={styles.appbarTitle}>Pago</Text>
      </View>
      <View style={styles.secure}>
        <View style={styles.lock}><View style={styles.lockShackle} /></View>
        <Text style={styles.secureText}>Seguro</Text>
      </View>
    </View>

    <ScrollView contentContainerStyle={styles.content}>
      <View style={styles.column}>
        <View style={[styles.mark, { backgroundColor: tone.markBg }]}>
          {phase === 'loading' || phase === 'opening'
            ? <ActivityIndicator color={tone.icon} />
            : <Glyph kind={copy.mark} color={tone.icon} />}
        </View>

        <View style={[styles.chip, { backgroundColor: tone.chipBg }]}>
          <Text accessibilityRole="header" style={[styles.chipText, { color: tone.chipText }]}>
            {copy.chip.toUpperCase()}
          </Text>
        </View>
        <Text accessibilityRole="header" style={styles.title}>{copy.title}</Text>
        <Text style={styles.intro}>{copy.intro}</Text>

        <View style={styles.order}>
          <View style={styles.orderRow}>
            <Text style={styles.orderLabel}>Pedido</Text>
            <Text style={styles.orderValue}>{orderNumber || '—'}</Text>
          </View>
          <View style={styles.orderRow}>
            <Text style={styles.orderLabel}>Comercio</Text>
            <Text style={styles.orderValue}>{order?.store_name ?? '—'}</Text>
          </View>
          <View style={styles.totalRow}>
            <Text style={styles.totalLabel}>{copy.totalLabel}</Text>
            <Text style={styles.totalValue}>{order ? money(order.total) : '—'}</Text>
          </View>
        </View>

        {copy.notice ? <Text accessibilityLiveRegion="polite"
          style={[styles.notice, { backgroundColor: tone.noticeBg, color: tone.noticeText }]}>
          {copy.notice}
        </Text> : null}

        {payment.message && (phase === 'ready' || phase === 'pending' || phase === 'uncertain')
          ? <Text accessibilityLiveRegion="polite"
            style={[styles.notice, { backgroundColor: tone.noticeBg, color: tone.noticeText }]}>
            {payment.message}
          </Text> : null}

        <View style={styles.detail}>
          <View style={styles.detailIcon}><Glyph kind={copy.detailIcon} color={tone.detail} size={24} /></View>
          <View style={styles.detailCopy}>
            <Text style={styles.detailTitle}>{copy.detailTitle.replace('{order}', orderNumber)}</Text>
            <Text style={styles.detailText}>{copy.detailText}</Text>
          </View>
        </View>

        {copy.secondDetail ? <View style={styles.detail}>
          <View style={styles.detailIcon}><Glyph kind="receipt" color={tone.detail} size={24} /></View>
          <View style={styles.detailCopy}>
            <Text style={styles.detailTitle}>Tu pedido queda reservado.</Text>
            <Text style={styles.detailText}>El comercio lo prepara cuando el pago se confirme.</Text>
          </View>
        </View> : null}

        <View style={styles.actions}>
          <Pressable accessibilityRole="button" accessibilityLabel={disabled ? `${copy.main}. Procesando` : copy.main}
            accessibilityState={{ disabled, busy }} disabled={disabled} onPress={onPrimary}
            style={({ pressed }) => [styles.primary, {
              backgroundColor: tone.primary,
              shadowColor: tone.glow,
              shadowOpacity: tone.glow === 'transparent' ? 0 : 0.2,
            }, disabled && styles.primaryDisabled, pressed && styles.pressed]}>
            <Text style={styles.primaryText}>{copy.main}</Text>
            {busy ? <ActivityIndicator color={colors.surface} /> : <Glyph kind={copy.mainIcon} color={colors.surface} size={20} />}
          </Pressable>
          <Text style={styles.hint}>{copy.hint}</Text>
          <Pressable accessibilityRole="button" onPress={onSecondary}
            style={({ pressed }) => [styles.secondary, pressed && styles.pressed]}>
            <Text style={styles.secondaryText}>{copy.secondary}</Text>
          </Pressable>
        </View>
      </View>
    </ScrollView>
  </SafeAreaView>;
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.canvas },
  appbar: { flexDirection: 'row', alignItems: 'center', gap: 8, paddingHorizontal: 16, paddingTop: 4, paddingBottom: 10 },
  back: {
    width: 44, height: 44, borderRadius: 22, backgroundColor: colors.surface,
    borderWidth: 1, borderColor: colors.border, alignItems: 'center', justifyContent: 'center',
  },
  backLabel: { color: colors.ink, fontSize: 26, lineHeight: 28, marginTop: -2 },
  pressed: { opacity: 0.72 },
  appbarCopy: { flex: 1, gap: 1, paddingLeft: 2 },
  eyebrow: { color: colors.muted, fontFamily: bold, fontSize: 8, letterSpacing: 1 },
  appbarTitle: { color: colors.ink, fontFamily: bold, fontSize: 15, letterSpacing: -0.3 },
  secure: {
    flexDirection: 'row', alignItems: 'center', gap: 4, paddingHorizontal: 9, paddingVertical: 7,
    borderRadius: 20, backgroundColor: colors.successSurface,
  },
  lock: { width: 9, height: 7, borderRadius: 1.5, backgroundColor: colors.success, marginTop: 2 },
  lockShackle: {
    position: 'absolute', top: -4, left: 1, width: 7, height: 6,
    borderWidth: 1.4, borderBottomWidth: 0, borderColor: colors.success, borderTopLeftRadius: 4, borderTopRightRadius: 4,
  },
  secureText: { color: colors.success, fontFamily: bold, fontSize: 10 },
  content: { paddingHorizontal: 18, paddingTop: 6, paddingBottom: 30 },
  column: { width: '100%', maxWidth: 448, alignSelf: 'center' },
  mark: { width: 64, height: 64, borderRadius: 22, alignItems: 'center', justifyContent: 'center', marginTop: 10, marginBottom: 18 },
  receipt: { width: 24, height: 27, borderWidth: 2, borderRadius: 4, paddingTop: 4, paddingHorizontal: 3, gap: 3, alignItems: 'center' },
  receiptLine: { height: 2, borderRadius: 1 },
  glyph: { fontFamily: bold },
  alert: { width: 26, height: 26, borderWidth: 2, borderRadius: 13, alignItems: 'center', justifyContent: 'center' },
  alertMark: { fontFamily: bold, fontSize: 15, lineHeight: 18 },
  clock: { width: 25, height: 25, borderWidth: 2, borderRadius: 13, alignItems: 'center', justifyContent: 'center' },
  clockHour: { position: 'absolute', width: 2, height: 6, top: 4, borderRadius: 1 },
  clockMinute: { position: 'absolute', width: 6, height: 2, left: 11, top: 11, borderRadius: 1 },
  shield: { width: 24, height: 26, borderWidth: 2, borderRadius: 8, alignItems: 'center', justifyContent: 'center' },
  shieldCheck: { fontFamily: bold, fontSize: 13, lineHeight: 16 },
  chip: { alignSelf: 'flex-start', borderRadius: 20, paddingHorizontal: 10, paddingVertical: 6, marginBottom: 12 },
  chipText: { fontFamily: bold, fontSize: 10, letterSpacing: 0.6 },
  title: { color: colors.ink, fontFamily: bold, fontSize: 30, lineHeight: 34, letterSpacing: -1.4, marginBottom: 10, maxWidth: 310 },
  intro: { color: colors.muted, fontFamily: 'Plus Jakarta Sans', fontSize: 13.5, lineHeight: 23, marginBottom: 20, maxWidth: 320 },
  order: {
    backgroundColor: colors.surface, borderRadius: 18, paddingHorizontal: 16, paddingTop: 15, paddingBottom: 14,
    marginBottom: 16, gap: 8,
    shadowColor: colors.shadow, shadowOpacity: 0.05, shadowRadius: 8, shadowOffset: { width: 0, height: 3 }, elevation: 1,
  },
  orderRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 12 },
  orderLabel: { color: colors.muted, fontFamily: 'Plus Jakarta Sans', fontSize: 12.5 },
  orderValue: { color: colors.ink, fontFamily: bold, fontSize: 13, flexShrink: 1, textAlign: 'right' },
  totalRow: {
    flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 12,
    borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.border, paddingTop: 12, marginTop: 3,
  },
  totalLabel: { color: colors.ink, fontFamily: bold, fontSize: 13 },
  totalValue: { color: colors.ink, fontFamily: bold, fontSize: 24, letterSpacing: -0.9 },
  notice: { borderRadius: 12, paddingHorizontal: 13, paddingVertical: 11, marginBottom: 16, fontFamily: 'Plus Jakarta Sans', fontSize: 11.5, lineHeight: 19.5 },
  detail: { flexDirection: 'row', alignItems: 'flex-start', gap: 11, marginVertical: 16 },
  detailIcon: { marginTop: 1, minWidth: 24, alignItems: 'center' },
  detailCopy: { flex: 1 },
  detailTitle: { color: colors.ink, fontFamily: bold, fontSize: 12.5, lineHeight: 18 },
  detailText: { color: colors.muted, fontFamily: 'Plus Jakarta Sans', fontSize: 11.5, lineHeight: 19.5, marginTop: 5 },
  actions: { paddingTop: 8 },
  primary: {
    minHeight: 54, borderRadius: 27, paddingHorizontal: 18, paddingVertical: 14,
    flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 12,
    shadowRadius: 18, shadowOffset: { width: 0, height: 8 }, elevation: 3,
  },
  primaryDisabled: { opacity: 0.6, shadowOpacity: 0, elevation: 0 },
  primaryText: { color: colors.surface, fontFamily: bold, fontSize: 17, flexShrink: 1 },
  hint: { color: colors.muted, fontFamily: 'Plus Jakarta Sans', fontSize: 10.5, lineHeight: 17, textAlign: 'center', marginTop: 10, marginBottom: 2, paddingHorizontal: 4 },
  secondary: { minHeight: 48, borderRadius: 24, alignItems: 'center', justifyContent: 'center', paddingHorizontal: 4, paddingVertical: 12 },
  secondaryText: { color: colors.ink, fontFamily: bold, fontSize: 12.5 },
});
