import { useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import type { Dossier } from '../lib/hub-api';
import { HubButton, HubCheck, HubNotice, HubTitle, s } from './hub-ui';
import { operationsColors as c, operationsType as t } from '@velzia/ui/src/operations-theme';

export function AgreementStep({ dossier, busy, uncertain, onAccept, onDiscard, onRefresh }: {
  dossier: Dossier; busy: boolean; uncertain: boolean;
  onAccept: () => void; onDiscard: () => void; onRefresh: () => void;
}) {
  const [consent, setConsent] = useState(false), [discard, setDiscard] = useState(false);
  return <View style={s.content}>
    <HubTitle step={3} eyebrow="TODO CLARO, ANTES DE SEGUIR" title={'Tu acuerdo.\nSin letra escondida.'}>Lee el documento completo antes de aceptarlo.</HubTitle>
    <View style={styles.contract}><Text style={styles.version}>VERSIÓN {dossier.evidence.contract.version}</Text><Text selectable style={styles.text}>{dossier.evidence.contract.text}</Text></View>
    <HubCheck label="He leído el acuerdo y acepto sus condiciones" checked={consent} disabled={busy || uncertain} onPress={() => setConsent(value => !value)} />
    <Text style={[s.body, { marginVertical: 18 }]}>La aceptación se registrará con tu cuenta: {dossier.evidence.email}. Podrás descargar una constancia.</Text>
    <HubButton disabled={!consent || uncertain} busy={busy} onPress={onAccept}>Aceptar acuerdo y enviar solicitud</HubButton>
    {uncertain && <><HubNotice error>No pudimos confirmar el resultado. Consulta el estado antes de volver a enviar.</HubNotice><HubButton secondary onPress={onRefresh}>Consultar estado de mi solicitud</HubButton></>}
    {!discard ? <HubButton secondary disabled={busy || uncertain} onPress={() => setDiscard(true)}>Cambiar datos o documentos</HubButton>
      : <><HubNotice>Se eliminará este borrador sin aceptación y sus documentos privados. Después podrás corregir y adjuntarlos de nuevo.</HubNotice>
        <HubButton secondary disabled={busy || uncertain} onPress={onDiscard}>Descartar borrador sin aceptar</HubButton><HubButton secondary disabled={busy} onPress={() => setDiscard(false)}>Conservar borrador</HubButton></>}
  </View>;
}
const styles = StyleSheet.create({
  contract: { backgroundColor: c.mist, borderWidth: 1, borderColor: c.line, borderRadius: 16, padding: 20, marginBottom: 20 },
  version: { fontFamily: t.bold, fontSize: 10, color: c.green, letterSpacing: .7, marginBottom: 15 },
  text: { fontFamily: t.regular, fontSize: 13, lineHeight: 24, color: c.graphite },
});
