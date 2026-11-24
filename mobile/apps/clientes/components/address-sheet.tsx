import { Image, Modal, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { bold, colors } from './discovery-ui';
import { useDeliveryAddress } from '../lib/delivery-address';
import { useCustomerSession } from './customer-session';

const regular = 'Plus Jakarta Sans';

/** Selector de dirección de entrega compartido por el encabezado y el carrito. */
export function AddressSheet({ visible, onClose }: { visible: boolean; onClose: () => void }) {
  const session = useCustomerSession();
  const { rows, selected, select, retry } = useDeliveryAddress();
  return <Modal visible={visible} transparent animationType="none" onRequestClose={onClose}>
    <SafeAreaView style={styles.backdrop}>
      <View style={styles.sheet} accessibilityViewIsModal>
        <Text accessibilityRole="header" style={styles.sheetTitle}>Tu ubicación</Text>
        {rows === 'loading' && <Text style={styles.text}>Cargando tus direcciones…</Text>}
        {rows === 'error' && <Pressable accessibilityRole="button" onPress={retry} style={styles.option}>
          <Text style={styles.title}>Reintentar cargar direcciones</Text>
        </Pressable>}
        {Array.isArray(rows) && (rows.length > 0
          ? <ScrollView style={styles.list}>
            {rows.map(item => <Pressable key={item.id} accessibilityRole="button"
              accessibilityState={{ selected: item.id === selected?.id }} style={styles.option}
              onPress={() => { select(item.id); onClose(); }}>
              <Text style={styles.title}>{item.label}{item.id === selected?.id ? ' ✓' : ''}</Text>
              <Text style={styles.text}>{item.address}</Text>
            </Pressable>)}
          </ScrollView>
          : session.status === 'ready'
            ? <View style={styles.empty}>
              <Image accessible={false} resizeMode="contain" style={styles.illustration}
                source={require('../assets/addresses-empty.png')} />
              <Text style={styles.emptyTitle}>Aún no tienes direcciones guardadas</Text>
              <Text style={[styles.text, styles.emptyText]}>Puedes indicar una dirección al hacer tu pedido.</Text>
            </View>
            : <Text style={styles.text}>Inicia sesión para ver tus direcciones guardadas. También puedes indicar una al hacer tu pedido.</Text>)}
        <Pressable accessibilityRole="button" onPress={onClose} style={styles.option}>
          <Text style={styles.title}>Cerrar</Text>
        </Pressable>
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
