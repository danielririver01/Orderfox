import { Pressable, StyleSheet, Text, View } from 'react-native';
import { operationsColors as c, operationsType as t } from './operations-theme';

export type RiderOffer = {
  id: string; payout: number; distanceKm: number; estimatedMinutes: number;
  pickupName: string; pickupAddress: string; destination: string; remainingSeconds: number;
};

/** R05: datos y vencimiento los controla el consumidor/servidor, nunca este componente. */
export function RiderOfferCard({ offer, busy = false, onAccept, onDecline }: {
  offer: RiderOffer; busy?: boolean; onAccept: () => void; onDecline: () => void;
}) {
  const expired = offer.remainingSeconds <= 0;
  const seconds = Math.max(0, Math.floor(offer.remainingSeconds));
  const clock = `${Math.floor(seconds / 60).toString().padStart(2, '0')}:${(seconds % 60).toString().padStart(2, '0')}`;
  return <View style={styles.content}>
    <Text style={styles.eyebrow}>VAMOS A LO TUYO</Text>
    <Text accessibilityRole="header" style={styles.title}>Hay una{ '\n' }nueva entrega.</Text>
    <Text style={styles.body}>Revisa el recorrido antes de decidir.</Text>
    <View style={styles.offer}>
      <View style={styles.row}><Text style={styles.offerLabel}>PAGO OFRECIDO</Text><Text style={styles.clock}>{expired ? 'Vencida' : clock}</Text></View>
      <View style={styles.amountRow}><Text style={styles.amount}>${offer.payout.toLocaleString('es-CO')}</Text><Text style={styles.currency}>COP</Text></View>
      <Text style={styles.offerCopy}>Esto es lo que recibes por la entrega.</Text>
      <View style={styles.metrics}><View style={styles.metric}><Text style={styles.metricNumber}>{offer.distanceKm.toLocaleString('es-CO')} km</Text><Text style={styles.metricLabel}>Recorrido estimado</Text></View>
        <View style={[styles.metric, styles.metricLast]}><Text style={styles.metricNumber}>{offer.estimatedMinutes} min</Text><Text style={styles.metricLabel}>Tiempo estimado</Text></View></View>
    </View>
    <View style={styles.route}><View style={styles.stop}><Text style={styles.point}>●</Text><View style={styles.stopCopy}><Text style={styles.stopLabel}>RECOGE EN</Text><Text style={styles.stopName}>{offer.pickupName}</Text><Text style={styles.stopAddress}>{offer.pickupAddress}</Text></View></View>
      <View style={styles.stop}><Text style={[styles.point, styles.destination]}>○</Text><View style={styles.stopCopy}><Text style={styles.stopLabel}>ENTREGA EN</Text><Text style={styles.stopName}>{offer.destination}</Text></View></View></View>
    <View style={styles.reassurance}><Text style={styles.check}>✓</Text><Text style={styles.reassuranceCopy}>Lo ofrecido es lo pagado.{ '\n' }<Text style={styles.body}>Rechazar una oferta no te penaliza.</Text></Text></View>
    <Pressable accessibilityRole="button" accessibilityState={{ disabled: expired || busy }} disabled={expired || busy} onPress={onAccept}
      style={({ pressed }) => [styles.accept, (expired || busy) && styles.disabled, pressed && styles.pressed]}>
      <Text style={styles.acceptLabel}>{expired ? 'Oferta vencida' : busy ? 'Confirmando…' : 'Aceptar entrega'}</Text><Text style={styles.arrow}>↗</Text>
    </Pressable>
    <Pressable accessibilityRole="button" accessibilityState={{ disabled: busy || expired }} disabled={busy || expired} onPress={onDecline} style={styles.decline}><Text style={styles.declineLabel}>Ahora no</Text></Pressable>
  </View>;
}

export function RiderWaiting() {
  return <View style={styles.content}>
    <Text style={styles.eyebrow}>VAMOS A LO TUYO</Text><Text accessibilityRole="header" style={styles.title}>Tu próxima{ '\n' }entrega empieza aquí.</Text>
    <Text style={styles.body}>Las ofertas mostrarán tu pago y el recorrido antes de que decidas.</Text>
    <View style={styles.empty}><Text style={styles.emptyMark}>↗</Text><Text style={styles.emptyTitle}>Aún no hay ofertas disponibles</Text>
      <Text style={styles.emptyCopy}>La recepción de entregas todavía está en preparación. Tu disponibilidad no se ha activado.</Text></View>
    <View style={styles.reassurance}><Text style={styles.check}>✓</Text><Text style={styles.reassuranceCopy}>Tu tiempo. Tu decisión.{ '\n' }<Text style={styles.body}>Rechazar una oferta no te penaliza.</Text></Text></View>
  </View>;
}

const styles = StyleSheet.create({
  content: { padding: 24, paddingTop: 22 }, eyebrow: { color: c.lime, fontFamily: t.bold, fontSize: 10, letterSpacing: 1.4 },
  title: { color: c.onDark, fontFamily: t.bold, fontSize: 35, lineHeight: 41, letterSpacing: -1.7, marginTop: 14, marginBottom: 12 },
  body: { color: c.mutedDark, fontFamily: t.regular, fontSize: 12, lineHeight: 21 },
  offer: { backgroundColor: c.panel, padding: 20, borderRadius: 20, marginTop: 26 }, row: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 10 },
  offerLabel: { color: c.graphite, fontFamily: t.bold, fontSize: 10, letterSpacing: .6 }, clock: { color: c.graphite, fontFamily: t.bold, fontSize: 11, backgroundColor: '#e1e8d8', padding: 6, borderRadius: 20, overflow: 'hidden' },
  amountRow: { flexDirection: 'row', alignItems: 'baseline', gap: 9, flexWrap: 'wrap', marginTop: 8 },
  amount: { color: c.graphite, fontFamily: t.bold, fontSize: 49, letterSpacing: -2.8 }, currency: { fontFamily: t.regular, color: c.green, fontSize: 11 },
  offerCopy: { color: '#515b48', fontFamily: t.regular, fontSize: 11, lineHeight: 19, marginTop: 4 },
  metrics: { flexDirection: 'row', gap: 16, marginTop: 18, paddingTop: 16, borderTopWidth: 1, borderTopColor: '#d8dfd0' },
  metric: { flex: 1 }, metricLast: { borderLeftWidth: 1, borderLeftColor: '#d8dfd0', paddingLeft: 18 },
  metricNumber: { color: c.graphite, fontFamily: t.bold, fontSize: 22 }, metricLabel: { color: '#515b48', fontFamily: t.regular, fontSize: 10, lineHeight: 18, marginTop: 5 },
  route: { marginVertical: 24, gap: 20 }, stop: { flexDirection: 'row', alignItems: 'center', gap: 14 }, point: { color: c.lime, fontSize: 18 }, destination: { color: c.onDark }, stopCopy: { flex: 1 },
  stopLabel: { color: c.mutedDark, fontFamily: t.bold, fontSize: 9, letterSpacing: 1 }, stopName: { color: c.onDark, fontFamily: t.bold, fontSize: 12, lineHeight: 20, marginTop: 6 }, stopAddress: { color: c.mutedDark, fontFamily: t.regular, fontSize: 11, lineHeight: 19, marginTop: 4 },
  reassurance: { paddingTop: 18, marginTop: 6, borderTopWidth: 1, borderTopColor: '#333c44', flexDirection: 'row', gap: 10 },
  check: { color: c.lime, fontSize: 20 }, reassuranceCopy: { color: c.onDark, fontFamily: t.regular, fontSize: 11, lineHeight: 21, flex: 1 },
  accept: { backgroundColor: c.lime, minHeight: 54, borderRadius: 12, padding: 17, flexDirection: 'row', gap: 10, alignItems: 'center', justifyContent: 'space-between', marginTop: 24 }, acceptLabel: { fontFamily: t.bold, color: c.graphite, fontSize: 13 }, arrow: { color: c.graphite, fontSize: 23 },
  decline: { minHeight: 48, alignItems: 'center', justifyContent: 'center' }, declineLabel: { fontFamily: t.regular, color: c.onDark, fontSize: 12 }, disabled: { opacity: .55 }, pressed: { opacity: .8 },
  empty: { padding: 24, borderRadius: 20, backgroundColor: '#222a31', marginTop: 30, marginBottom: 28 }, emptyMark: { color: c.lime, fontSize: 45 }, emptyTitle: { fontFamily: t.bold, color: c.onDark, fontSize: 20, lineHeight: 29, marginVertical: 12 }, emptyCopy: { fontFamily: t.regular, color: c.mutedDark, fontSize: 13, lineHeight: 23 },
});
