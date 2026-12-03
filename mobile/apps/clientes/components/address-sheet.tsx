import { Image, Modal, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { bold, colors } from './discovery-ui';
import { useDeliveryAddress } from '../lib/delivery-address';
import { useCustomerSession } from './customer-session';
import { useEffect, useState } from 'react';
import type { MarketplaceDeliveryAddress } from '@velzia/api-client';
import { AddressEditor } from './address-editor';

const regular = 'Plus Jakarta Sans';

/** Selector de dirección de entrega compartido por el encabezado y el carrito. */
export function AddressSheet({ visible, onClose }: { visible: boolean; onClose: () => void }) {
  const session = useCustomerSession();
  const { rows, selected, select, retry } = useDeliveryAddress();
  const [editing, setEditing] = useState<MarketplaceDeliveryAddress | null | undefined>();
  useEffect(() => { setEditing(undefined); }, [visible, session.id]);
  const editorOpen = editing !== undefined && session.status === 'ready';
  return <Modal visible={visible} transparent animationType="none" onRequestClose={onClose}>
    <SafeAreaView style={styles.backdrop}>
      <View style={[styles.sheet, editorOpen && styles.editorSheet]} accessibilityViewIsModal>
        {editorOpen ? <AddressEditor key={editing?.id ?? 'new'} initial={editing ?? undefined}
          onCancel={() => setEditing(undefined)} onSaved={() => { setEditing(undefined); onClose(); }} /> : <>
        <Text accessibilityRole="header" style={styles.sheetTitle}>Tu ubicación</Text>
        {rows === 'loading' && <Text style={styles.text}>Cargando tus direcciones…</Text>}
        {rows === 'error' && <Pressable accessibilityRole="button" onPress={retry} style={styles.option}>
          <Text style={styles.title}>Reintentar cargar direcciones</Text>
        </Pressable>}
        {Array.isArray(rows) && (rows.length > 0
          ? <ScrollView style={styles.list}>
            {rows.map(item => <View key={item.id} style={styles.row}><Pressable accessibilityRole="button"
              accessibilityState={{ selected: item.id === selected?.id }} style={[styles.option, styles.select]}
              onPress={() => { select(item.id); onClose(); }}>
              <Text style={styles.title}>{item.label}{item.id === selected?.id ? ' ✓' : ''}</Text>
              <Text style={styles.text}>{item.address}</Text>
            </Pressable><Pressable accessibilityRole="button" accessibilityLabel={`Editar ${item.label}`}
              style={styles.edit} onPress={() => setEditing(item)}><Text style={styles.title}>Editar</Text></Pressable></View>)}
          </ScrollView>
          : session.status === 'ready'
            ? <View style={styles.empty}>
              <Image accessible={false} resizeMode="contain" style={styles.illustration}
                source={require('../assets/addresses-empty.png')} />
              <Text style={styles.emptyTitle}>Aún no tienes direcciones guardadas</Text>
              <Text style={[styles.text, styles.emptyText]}>Agrega una dirección y confirma el punto de entrega.</Text>
            </View>
            : <Text style={styles.text}>Inicia sesión para ver tus direcciones guardadas. También puedes indicar una al hacer tu pedido.</Text>)}
        {session.status === 'ready' && <Pressable accessibilityRole="button" onPress={() => setEditing(null)} style={styles.add}>
          <Text style={styles.addText}>Agregar dirección</Text>
        </Pressable>}
        <Pressable accessibilityRole="button" onPress={onClose} style={styles.option}>
          <Text style={styles.title}>Cerrar</Text>
        </Pressable>
        </>}
      </View>
    </SafeAreaView>
  </Modal>;
}

const styles = StyleSheet.create({
  backdrop: { flex: 1, justifyContent: 'flex-end', backgroundColor: colors.scrim },
  sheet: {
    padding: 20, gap: 12, backgroundColor: colors.surface,
    borderTopLeftRadius: 20, borderTopRightRadius: 20,
  },
  sheetTitle: { color: colors.ink, fontFamily: bold, fontSize: 18 },
  editorSheet: { height: '94%', padding: 0, gap: 0 },
  row: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  select: { flex: 1 },
  edit: { minHeight: 44, minWidth: 48, justifyContent: 'center' },
  add: { minHeight: 48, borderRadius: 14, justifyContent: 'center', alignItems: 'center', backgroundColor: colors.action },
  addText: { fontFamily: bold, color: colors.onAction, fontSize: 13 },
  empty: { alignItems: 'center', gap: 6, paddingVertical: 8 },
  illustration: { width: 122, height: 82 },
  emptyTitle: { color: colors.ink, fontFamily: bold, fontSize: 14, textAlign: 'center' },
  emptyText: { textAlign: 'center' },
  list: { maxHeight: 260 },
  option: {
    minHeight: 44, justifyContent: 'center', borderBottomWidth: StyleSheet.hairlineWidth,
    borderColor: colors.border, paddingVertical: 8,
  },
  title: { color: colors.ink, fontFamily: bold, fontSize: 13 },
  text: { color: colors.muted, fontFamily: regular, fontSize: 12 },
});
