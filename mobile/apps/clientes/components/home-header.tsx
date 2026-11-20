import { useRouter } from 'expo-router';
import { useState } from 'react';
import { Image, Pressable, StyleSheet, Text, View } from 'react-native';
import { bold, colors } from './discovery-ui';
import { ProfileAvatar } from './profile-avatar';
import { AddressSheet } from './address-sheet';
import { useCart } from '../lib/cart';
import { useDeliveryAddress } from '../lib/delivery-address';

const regular = 'Plus Jakarta Sans';

function CartIcon({ size = 22 }: { size?: number }) {
  return <View accessible={false} style={{ width: size, height: size }}>
    <View style={styles.cartHandle} />
    <View style={styles.cartBasket} />
    <View style={styles.cartWheels}><View style={styles.cartWheel} /><View style={styles.cartWheel} /></View>
  </View>;
}

/**
 * Encabezado aprobado de Inicio: V, ubicación real del cliente,
 * perfil y carrito.
 */
export function HomeHeader() {
  const [open, setOpen] = useState(false);
  const { selected } = useDeliveryAddress();
  const { cart } = useCart();
  const router = useRouter();
  const quantity = cart?.lines.reduce((sum, line) => sum + line.quantity, 0) ?? 0;

  return <>
    <View style={styles.header}>
      <Image accessible={false} source={require('../assets/explore-velzia-v.png')} style={styles.mark} />
      <View style={styles.separator} />
      <Pressable accessibilityRole="button" accessibilityLabel="Elegir dirección de entrega"
        accessibilityValue={{ text: selected?.address ?? 'Sin dirección seleccionada' }}
        onPress={() => setOpen(true)} style={styles.addressAction}>
        <Image accessible={false} source={require('../assets/location.png')} style={styles.pin} />
        <View style={styles.addressCopy}>
          <Text style={styles.addressTitle}>Tu ubicación</Text>
          <Text numberOfLines={1} style={styles.addressText}>
            {selected?.address ?? 'Elige tu dirección'}
          </Text>
        </View>
        <Text accessible={false} style={styles.chevron}>⌄</Text>
      </Pressable>
      <ProfileAvatar />
      <Pressable accessibilityRole="button" accessibilityLabel={quantity ? `Carrito, ${quantity} en total` : 'Carrito'}
        onPress={() => router.push('/carrito')} style={styles.cartAction}>
        <CartIcon />
        {quantity > 0 && <Text accessible={false} style={styles.cartBadge}>{quantity > 99 ? '99+' : quantity}</Text>}
      </Pressable>
    </View>

    <AddressSheet visible={open} onClose={() => setOpen(false)} />
  </>;
}

const styles = StyleSheet.create({
  header: {
    width: '100%', maxWidth: 460, alignSelf: 'center', paddingHorizontal: 16,
    flexDirection: 'row', alignItems: 'center', gap: 8, minHeight: 56,
  },
  mark: { width: 30, height: 27, resizeMode: 'contain' },
  separator: { width: StyleSheet.hairlineWidth, height: 26, backgroundColor: colors.border },
  addressAction: { flex: 1, minHeight: 44, flexDirection: 'row', alignItems: 'center', gap: 6 },
  pin: { width: 18, height: 18, tintColor: colors.ink },
  addressCopy: { flex: 1 },
  addressTitle: { color: colors.ink, fontFamily: bold, fontSize: 13 },
  addressText: { color: colors.muted, fontFamily: regular, fontSize: 12 },
  chevron: { fontSize: 15, color: colors.ink, marginTop: -4 },
  cartAction: { width: 42, height: 42, alignItems: 'center', justifyContent: 'center' },
  cartBadge: {
    position: 'absolute', top: 1, right: 0, minWidth: 16, paddingHorizontal: 3, borderRadius: 9,
    backgroundColor: colors.accent, color: colors.surface, textAlign: 'center', fontSize: 10,
  },
  cartHandle: { position: 'absolute', top: 3, left: 1, width: 5, borderTopWidth: 1.6, borderColor: colors.ink },
  cartBasket: {
    position: 'absolute', left: 5, top: 5, width: 15, height: 9,
    borderWidth: 1.6, borderColor: colors.ink, borderBottomLeftRadius: 3, borderBottomRightRadius: 3,
    transform: [{ skewX: '-10deg' }],
  },
  cartWheels: { position: 'absolute', left: 7, top: 16, flexDirection: 'row', gap: 6 },
  cartWheel: { width: 3, height: 3, borderRadius: 2, backgroundColor: colors.ink },
});
