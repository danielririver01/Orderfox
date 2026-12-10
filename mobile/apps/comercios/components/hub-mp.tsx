import { useRef, useState } from 'react';
import type { ComponentRef } from 'react';
import { AccessibilityInfo, ActivityIndicator, findNodeHandle, Modal, Platform, Pressable, StyleSheet, Text, View } from 'react-native';
import { operationsColors as c, operationsType as t } from '@velzia/ui/src/operations-theme';
import { useOperationsScrollReset } from '@velzia/ui/src/operations-shell';
import { hubMPApi } from '../lib/hub-mp-api';
import { useHubMP } from '../lib/use-hub-mp';
import { MPIcon } from './hub-mp-icons';

const copy = {
  disconnected: { title: 'Conecta tu Mercado Pago.', intro: 'Recibe los pagos directamente en la cuenta de tu comercio.', status: 'Sin conectar', note: 'Conecta tu cuenta para habilitar los cobros en línea.', action: 'Conectar cuenta', hint: 'Se abrirá Mercado Pago para autorizar el acceso.' },
  connected: { title: 'Tu cuenta está conectada.', intro: 'Consulta el estado de conexión de Mercado Pago de tu comercio.', status: 'Conexión activa', note: 'La conexión permite iniciar cobros en este entorno de prueba.', action: 'Consultar estado', hint: 'Los pagos y sus estados se confirman desde el servidor.' },
  reconnect_required: { title: 'Vuelve a conectar tu cuenta.', intro: 'La conexión necesita una nueva autorización para iniciar cobros.', status: 'Requiere atención', note: 'Los pagos anteriores y su historial se conservan.', action: 'Conectar de nuevo', hint: 'Autoriza el acceso desde tu cuenta de Mercado Pago.' },
  waiting: { title: 'Termina la autorización.', intro: 'Autoriza el acceso en Mercado Pago y vuelve a Hub para consultar.', status: 'Por confirmar', note: 'Abrir Mercado Pago no confirma que tu cuenta esté conectada.', action: 'Consultar estado', hint: 'No vuelvas a conectar solo porque tarda en responder.' },
  loading: { title: 'Consultando tu cuenta.', intro: 'Estamos comprobando el estado actualizado de la conexión.', status: 'Consultando…', note: 'Espera la confirmación antes de realizar otra acción.', action: 'Consultando…', hint: 'Un estado anterior no confirma la conexión actual.' },
  error: { title: 'No pudimos consultar tu cuenta.', intro: 'Comprueba la conexión y vuelve a consultar el estado.', status: 'Sin confirmar', note: 'No damos por conectada ni desconectada tu cuenta sin confirmación.', action: 'Reintentar consulta', hint: 'Consultar no repite la autorización ni inicia un cobro.' },
};

export function HubMPConnection({ onBack, api = hubMPApi, openBrowser }: { onBack: () => void; api?: typeof hubMPApi; openBrowser?: (url: string) => Promise<unknown> }) {
  const { state, connect, resume, disconnect } = useHubMP(api, openBrowser);
  const [confirm, setConfirm] = useState(false);
  const title = useRef<ComponentRef<typeof Text>>(null);
  const busy = ['idle', 'loading', 'launching', 'refreshing', 'disconnecting'].includes(state.phase);
  const kind = busy ? 'loading' : state.phase === 'waiting' ? 'waiting' : state.phase === 'error' ? 'error' : state.connection?.status ?? 'disconnected';
  const view = copy[kind], isConnected = kind === 'connected';
  const unavailable = isConnected && !state.connection?.ready_for_sandbox_payments;
  useOperationsScrollReset('mp');
  const mainAction = () => { if (kind === 'disconnected' || kind === 'reconnect_required') void connect(); else void resume(); };
  const action = (label: string, onPress: () => void, secondary = false, disabled = false, centered = false) =>
    <Pressable accessibilityRole="button" accessibilityState={{ disabled, busy: disabled && busy }} disabled={disabled} onPress={onPress}
      style={({ pressed }) => [s.button, secondary && s.secondary, centered && s.centered, disabled && s.disabled, pressed && s.pressed]}>
      <Text style={[s.buttonText, secondary && s.secondaryText]}>{label}</Text>
      {!secondary && !centered && (disabled ? <ActivityIndicator size="small" color={c.graphite} /> : <Text accessible={false} style={s.arrow}>{kind === 'disconnected' || kind === 'reconnect_required' ? '↗' : '↻'}</Text>)}
    </Pressable>;
  return <View style={s.content}>
    <Pressable accessibilityRole="button" onPress={onBack} style={s.back}><Text style={s.backText}>← Volver a mi comercio</Text></Pressable>
    <Text style={s.eyebrow}>COBROS DE TU COMERCIO</Text>
    <Text accessibilityRole="header" style={s.title}>{view.title}</Text><Text style={s.intro}>{view.intro}</Text>
    <View style={s.card}>
      <View style={s.provider}><Text style={s.providerName}>Mercado Pago</Text><Text style={s.environment}>Entorno de prueba</Text></View>
      <View style={s.connection}>
        <View style={[s.mark, isConnected && s.markConnected]}><MPIcon name={isConnected ? 'check' : kind === 'loading' || kind === 'waiting' ? 'waiting' : 'link'} color={isConnected ? c.graphite : c.lime} /></View>
        <View style={s.statusBody}><Text style={s.cardLabel}>ESTADO DE LA CUENTA</Text><Text accessibilityLiveRegion="polite" style={s.status}>{unavailable ? 'Cuenta conectada' : view.status}</Text></View>
      </View>
      <Text style={s.cardNote}>{unavailable ? 'Los cobros en línea no están habilitados en este entorno.' : view.note}</Text>
    </View>
    {state.message && <Text accessibilityRole="alert" accessibilityLiveRegion="polite" style={s.notice}>{state.message}</Text>}
    <View style={s.detail}><MPIcon name="shield" /><View style={s.detailBody}><Text style={s.detailTitle}>Tus claves, protegidas.</Text><Text style={s.detailText}>Autorizas en Mercado Pago. Tus claves no se guardan en este celular.</Text></View></View>
    <View style={s.detail}><MPIcon name="receipt" /><View style={s.detailBody}><Text style={s.detailTitle}>Tu historial se conserva.</Text><Text style={s.detailText}>Desconectar no elimina los pagos anteriores de tus pedidos.</Text></View></View>
    {action(view.action, mainAction, false, busy)}
    <Text style={s.hint}>{view.hint}</Text>
    {action(isConnected ? 'Desconectar cuenta' : kind === 'waiting' || kind === 'error' ? 'Volver a mi comercio' : 'Consultar estado',
      () => { if (isConnected) setConfirm(true); else if (kind === 'waiting' || kind === 'error') onBack(); else void resume(); }, true, busy)}
    <Modal visible={confirm} transparent animationType="fade" onRequestClose={() => setConfirm(false)} onShow={() => {
      if (Platform.OS !== 'web') { const node = findNodeHandle(title.current); if (node) AccessibilityInfo.setAccessibilityFocus(node); }
    }}>
      <View style={s.backdrop}><View accessibilityViewIsModal role="dialog" accessibilityLabel="Desconectar Mercado Pago" style={s.dialog}>
        <MPIcon name="unlink" /><Text ref={title} accessible accessibilityRole="header" style={s.dialogTitle}>¿Desconectar{ '\n' }Mercado Pago?</Text>
        <Text style={s.dialogBody}>Se bloquearán los cobros nuevos y se solicitará el cierre de los enlaces pendientes.</Text>
        <Text style={s.dialogSafe}>Tus pagos anteriores y su historial se conservan.</Text>
        {action('Sí, desconectar', () => { setConfirm(false); void disconnect(); }, false, false, true)}
        {action('Mantener conectada', () => setConfirm(false), true)}
      </View></View>
    </Modal>
  </View>;
}

const s = StyleSheet.create({
  content: { paddingHorizontal: 24, paddingBottom: 28 },
  back: { minHeight: 44, justifyContent: 'center', marginBottom: 17 }, backText: { fontFamily: t.regular, fontSize: 11, color: c.muted },
  eyebrow: { fontFamily: t.bold, fontSize: 10, letterSpacing: 1.3, color: c.green },
  title: { fontFamily: t.bold, fontSize: 30, lineHeight: 35, letterSpacing: -1.35, color: c.graphite, marginTop: 13, marginBottom: 12 },
  intro: { fontFamily: t.regular, color: c.muted, fontSize: 13, lineHeight: 23, marginBottom: 23 },
  card: { paddingHorizontal: 20, paddingTop: 19, paddingBottom: 17, borderRadius: 20, backgroundColor: c.graphite, marginBottom: 20 },
  provider: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 8 }, providerName: { fontFamily: t.bold, fontSize: 12, color: c.white },
  environment: { color: '#cad3bd', borderWidth: 1, borderColor: '#ffffff29', borderRadius: 20, paddingVertical: 5, paddingHorizontal: 7, fontFamily: t.regular, fontSize: 8 },
  connection: { flexDirection: 'row', gap: 13, alignItems: 'center', paddingTop: 23, paddingBottom: 20 },
  mark: { width: 48, height: 48, borderRadius: 15, borderWidth: 1, borderColor: '#ffffff20', backgroundColor: '#ffffff0f', justifyContent: 'center', alignItems: 'center' },
  markConnected: { backgroundColor: c.lime, borderColor: c.lime }, statusBody: { flex: 1 },
  cardLabel: { fontFamily: t.regular, fontSize: 8, letterSpacing: 1, color: c.mutedDark, marginBottom: 8 },
  status: { fontFamily: t.bold, fontSize: 22, lineHeight: 28, letterSpacing: -.6, color: c.white },
  cardNote: { borderTopWidth: 1, borderTopColor: '#ffffff20', paddingTop: 13, fontFamily: t.regular, fontSize: 10, lineHeight: 18, color: '#bdc6cf' },
  detail: { flexDirection: 'row', gap: 12, marginBottom: 18, alignItems: 'flex-start' }, detailBody: { flex: 1 },
  detailTitle: { fontFamily: t.bold, fontSize: 12, lineHeight: 20, color: c.graphite }, detailText: { fontFamily: t.regular, fontSize: 11, lineHeight: 20, color: c.muted, marginTop: 6 },
  button: { minHeight: 54, borderRadius: 12, backgroundColor: c.lime, paddingVertical: 14, paddingHorizontal: 17, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 12, marginTop: 13 },
  buttonText: { fontFamily: t.bold, fontSize: 13, lineHeight: 21, color: c.graphite, flexShrink: 1 }, arrow: { fontFamily: t.bold, fontSize: 22, color: c.graphite },
  secondary: { backgroundColor: c.white, minHeight: 44, justifyContent: 'center', marginTop: 0, padding: 12 }, secondaryText: { fontFamily: t.regular, color: c.muted, fontSize: 11, textAlign: 'center' },
  centered: { justifyContent: 'center' },
  hint: { fontFamily: t.regular, fontSize: 10, lineHeight: 18, color: c.muted, textAlign: 'center', marginTop: 10, marginBottom: 4 },
  disabled: { opacity: .55 }, pressed: { opacity: .75 }, notice: { fontFamily: t.regular, color: c.muted, backgroundColor: c.mist, fontSize: 11, lineHeight: 20, borderRadius: 10, padding: 14, marginBottom: 18 },
  backdrop: { flex: 1, justifyContent: 'center', alignItems: 'center', backgroundColor: '#15191e66', padding: 16 },
  dialog: { width: '100%', maxWidth: 366, backgroundColor: c.white, borderRadius: 24, padding: 27 },
  dialogTitle: { fontFamily: t.bold, fontSize: 27, lineHeight: 33, letterSpacing: -1, color: c.graphite, marginVertical: 17 },
  dialogBody: { fontFamily: t.regular, fontSize: 12, lineHeight: 23, color: c.muted }, dialogSafe: { fontFamily: t.regular, fontSize: 12, lineHeight: 23, color: c.graphite, backgroundColor: c.mist, padding: 12, borderRadius: 10, marginVertical: 16 },
});
