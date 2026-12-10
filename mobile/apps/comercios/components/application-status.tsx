import { StyleSheet, Text, View } from 'react-native';
import type { Dossier, MerchantProfile } from '../lib/hub-api';
import { HubButton, HubNotice, HubTitle, s } from './hub-ui';
import { operationsColors as c, operationsType as t } from '@velzia/ui/src/operations-theme';

export function ApplicationStatus({ dossier, profile, busy, onRefresh, onCorrect, onReceipt, onPayments }: {
  dossier: Dossier | null; profile: MerchantProfile; busy: boolean; onRefresh: () => void; onCorrect: () => void; onReceipt: () => void;
  onPayments: () => void;
}) {
  const approved = profile.published && dossier?.status === 'approved';
  const observed = dossier?.status === 'observed';
  return <View style={s.content}>
    <Text style={styles.mark}>{approved ? '✓' : observed ? '!' : '○'}</Text>
    <HubTitle eyebrow={profile.name} title={approved ? 'Tu comercio ya está activo.' : observed ? 'Un detalle por corregir.' : 'Tu solicitud está recibida.'}>
      {approved ? 'Tu vitrina está habilitada en marketplace. Los cobros en línea requieren conectar Mercado Pago.'
        : observed ? 'Revisa el motivo y corrige tu solicitud desde aquí.' : 'La activación se completa cuando las verificaciones son favorables. Si se necesita ayuda, te indicaremos el motivo.'}
    </HubTitle>
    {observed && <HubNotice error>{dossier.reason || profile.reason || 'Consulta el estado para conocer la corrección necesaria.'}</HubNotice>}
    <View style={styles.box}><Text style={s.label}>Datos y documentos</Text><Text style={s.body}>Recibidos</Text>
      <Text style={[s.label, { marginTop: 20 }]}>Aceptación electrónica</Text><Text style={s.body}>{dossier?.accepted_at ? new Date(dossier.accepted_at).toLocaleString('es-CO', { timeZone: 'UTC' }) + ' UTC' : 'Sin aceptación registrada'}</Text>
      <Text style={[s.label, { marginTop: 20 }]}>Verificación</Text><Text style={s.body}>{approved ? 'Aprobada' : observed ? 'Requiere corrección' : 'Pendiente de completar'}</Text></View>
    {!approved && !observed && <HubNotice>Tu comercio todavía no es visible en marketplace. No se activa únicamente por adjuntar archivos.</HubNotice>}
    {observed && <HubButton busy={busy} onPress={onCorrect}>Corregir y reenviar</HubButton>}
    {approved && <HubButton busy={busy} onPress={onPayments}>Conectar Mercado Pago</HubButton>}
    <HubButton secondary busy={busy} onPress={onRefresh}>Consultar estado actualizado</HubButton>
    {!!dossier?.accepted_at && <HubButton secondary busy={busy} onPress={onReceipt}>Descargar mi constancia</HubButton>}
  </View>;
}
const styles = StyleSheet.create({
  mark: { color: c.green, fontFamily: t.bold, fontSize: 44, marginBottom: 23 },
  box: { backgroundColor: c.mist, borderWidth: 1, borderColor: c.line, borderRadius: 16, padding: 20, marginVertical: 12 },
});
