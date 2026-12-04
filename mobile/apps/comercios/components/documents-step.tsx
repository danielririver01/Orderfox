import { Pressable, StyleSheet, Text, View } from 'react-native';
import { documentKinds, type DocumentKind, type Documents } from '../lib/hub-api';
import { HubButton, HubField, HubTitle, s } from './hub-ui';
import { HubDocumentIcon } from './hub-document-icon';
import { operationsColors as c, operationsType as t } from '@velzia/ui/src/operations-theme';

const labels: Record<DocumentKind, string> = { identity: 'Documento de identidad', selfie: 'Tu selfie' };
export function DocumentsStep({ name, documentId, documents, busy, onName, onDocumentId, onPick, onSubmit, onBack, available }: {
  name: string; documentId: string; documents: Documents; busy: boolean; available: boolean;
  onName: (value: string) => void; onDocumentId: (value: string) => void; onPick: (kind: DocumentKind) => void;
  onSubmit: () => void; onBack: () => void;
}) {
  const complete = name.trim().length >= 2 && documentId.trim().length >= 3 && documentKinds.every(kind => documents[kind]);
  return <View style={s.content}>
    <Pressable accessibilityRole="button" disabled={busy} onPress={onBack} style={s.back}><Text style={s.backText}>← Volver a datos del negocio</Text></Pressable>
    <HubTitle step={2} eyebrow="SOLO PARA VERIFICARTE" title={'Detrás del negocio,\nestás tú.'}>Tus documentos son privados. Solo se usan para verificar tu solicitud.</HubTitle>
    <HubField label="Nombre legal" value={name} onChangeText={onName} maxLength={120} editable={!busy} autoComplete="name" />
    <HubField label="Identificación" value={documentId} onChangeText={onDocumentId} maxLength={40} editable={!busy} />
    {documentKinds.map(kind => <Pressable key={kind} accessibilityRole="button" accessibilityLabel={`Adjuntar ${labels[kind]}`} disabled={busy} onPress={() => onPick(kind)} style={styles.document}>
      <HubDocumentIcon selfie={kind === 'selfie'} />
      <View style={s.flex}><Text style={s.label}>{labels[kind]}</Text><Text style={styles.detail}>{documents[kind]?.name || (kind === 'selfie' ? 'JPG o PNG · hasta 3 MB' : 'PDF, JPG o PNG · hasta 3 MB')}</Text></View><Text style={styles.symbol}>{documents[kind] ? '✓' : '＋'}</Text>
    </Pressable>)}
    <Text style={styles.privacy}>Para este registro no exigimos copia del RUT ni certificado bancario. Los requisitos de cobro se completan al conectar Mercado Pago.</Text>
    <HubButton disabled={!complete || !available} busy={busy} onPress={onSubmit}>Guardar documentos y leer acuerdo</HubButton>
  </View>;
}
const styles = StyleSheet.create({
  document: { flexDirection: 'row', gap: 12, alignItems: 'center', minHeight: 80, borderBottomColor: c.line, borderBottomWidth: 1, paddingVertical: 12 },
  detail: { color: c.muted, fontFamily: t.regular, fontSize: 11, lineHeight: 19 },
  symbol: { color: c.green, fontSize: 23 }, privacy: { color: c.muted, fontFamily: t.regular, fontSize: 11, lineHeight: 21, marginVertical: 22 },
});
