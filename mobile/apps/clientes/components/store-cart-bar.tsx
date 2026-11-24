import { Link } from 'expo-router';
import { Image, Pressable, StyleSheet, Text, View } from 'react-native';
import { colors } from '../lib/colors';
import { lineUnitPrice, money, useCart } from '../lib/cart';

/** Resumen del CartProvider existente; no mantiene estado ni calcula el domicilio. */
export function StoreCartBar({ storeId }: { storeId: number }) {
  const { cart } = useCart();
  if (!cart || cart.store.id !== storeId) return null;
  const quantity = cart.lines.reduce((sum, line) => sum + line.quantity, 0);
  if (quantity === 0) return null;
  const subtotal = cart.lines.reduce((sum, line) =>
    sum + lineUnitPrice(line.product, line.modifierIds) * line.quantity, 0);
  const units = `${quantity} ${quantity === 1 ? 'unidad' : 'unidades'}`;

  return <View style={styles.container}>
    <Link href="/carrito" asChild>
      <Pressable testID="store-cart-bar" accessibilityRole="link" accessibilityLiveRegion="polite"
        accessibilityLabel={`Ver carrito, ${units}, subtotal ${money(subtotal)}`} style={styles.bar}>
        <Image accessible={false} source={require('../assets/category-icons/shopping-basket.png')}
          resizeMode="contain" style={styles.icon} />
        <View style={styles.copy}>
          <Text style={styles.action}>Ver carrito</Text>
          <Text style={styles.detail}>{units}</Text>
        </View>
        <View style={styles.amount}>
          <Text style={styles.detail}>Subtotal</Text>
          <Text style={styles.price}>{money(subtotal)}</Text>
        </View>
      </Pressable>
    </Link>
  </View>;
}

const styles = StyleSheet.create({
  container: { width: '100%', maxWidth: 420, alignSelf: 'center', paddingHorizontal: 16, paddingVertical: 8 },
  bar: { minHeight: 60, borderRadius: 18, backgroundColor: colors.action,
    flexDirection: 'row', alignItems: 'center', gap: 12, paddingHorizontal: 16, paddingVertical: 10 },
  icon: { width: 24, height: 24, tintColor: colors.onAction },
  copy: { flex: 1, gap: 2 },
  action: { color: colors.onAction, fontFamily: 'Plus Jakarta Sans Bold', fontSize: 14, lineHeight: 19 },
  detail: { color: colors.onAction, opacity: .85, fontFamily: 'Plus Jakarta Sans', fontSize: 12, lineHeight: 16 },
  amount: { alignItems: 'flex-end', gap: 2 },
  price: { color: colors.onAction, fontFamily: 'Plus Jakarta Sans Bold', fontSize: 16, lineHeight: 21 },
});
