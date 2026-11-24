import { StyleSheet, Text, View } from 'react-native';
import type { StyleProp, ViewStyle } from 'react-native';
import { bold, colors } from './discovery-ui';

/** Iniciales (1–2 letras) del comercio: identidad de respaldo cuando no hay logotipo. */
export function storeInitials(name: string): string {
  const words = name.trim().split(/\s+/).filter(Boolean);
  if (!words.length) return '?';
  const last = words.length > 1 ? words[words.length - 1].charAt(0) : '';
  return (words[0].charAt(0) + last).toUpperCase();
}

/** Círculo de identidad del comercio superpuesto a la foto del producto. */
export function StoreBadge({ name, style }: { name: string; style?: StyleProp<ViewStyle> }) {
  return <View accessible={false} style={[styles.badge, style]}>
    <Text numberOfLines={1} style={styles.badgeText}>{storeInitials(name)}</Text>
  </View>;
}

const styles = StyleSheet.create({
  badge: {
    position: 'absolute', left: 8, bottom: 8, width: 28, height: 28, borderRadius: 14,
    backgroundColor: colors.surface, alignItems: 'center', justifyContent: 'center',
    shadowColor: colors.shadow, shadowOpacity: 0.22, shadowRadius: 3, shadowOffset: { width: 0, height: 1 },
    elevation: 2,
  },
  badgeText: { color: colors.ink, fontFamily: bold, fontSize: 11 },
});
