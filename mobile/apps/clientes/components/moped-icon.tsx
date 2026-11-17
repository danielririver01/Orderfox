import { StyleSheet, View } from 'react-native';
import { colors } from './discovery-ui';

/**
 * Moto de reparto dibujada con vistas (sin dependencias nuevas).
 * Carenado trasero, sillín, escudo frontal, manillar y dos ruedas: silueta de moto.
 */
export function MopedIcon({ color = colors.ink, size = 22 }: { color?: string; size?: number }) {
  const scale = size / 22;
  return <View accessible={false} style={{ width: size, height: size }}>
    <View style={[styles.canvas, scale !== 1 && { transform: [{ scale }] }]}>
      <View style={[styles.wheel, { borderColor: color }]} />
      <View style={[styles.wheel, styles.frontWheel, { borderColor: color }]} />
      <View style={[styles.deck, { backgroundColor: color }]} />
      <View style={[styles.rearBody, { backgroundColor: color }]} />
      <View style={[styles.seat, { backgroundColor: color }]} />
      <View style={[styles.shield, { backgroundColor: color }]} />
      <View style={[styles.stem, { backgroundColor: color }]} />
      <View style={[styles.bar, { backgroundColor: color }]} />
    </View>
  </View>;
}

const styles = StyleSheet.create({
  canvas: { width: 22, height: 22 },
  wheel: {
    position: 'absolute', left: 1.4, top: 13.4, width: 6.2, height: 6.2,
    borderRadius: 3.1, borderWidth: 1.5,
  },
  frontWheel: { left: 13.6 },
  deck: { position: 'absolute', left: 9.2, top: 12.8, width: 4.2, height: 1.6, borderRadius: 1 },
  rearBody: { position: 'absolute', left: 4.2, top: 9.4, width: 6.6, height: 4.6, borderRadius: 2 },
  seat: { position: 'absolute', left: 3.4, top: 7.6, width: 6, height: 2, borderRadius: 1 },
  shield: {
    position: 'absolute', left: 12.9, top: 9.4, width: 2.1, height: 5.2,
    borderRadius: 1, transform: [{ rotate: '-8deg' }],
  },
  stem: {
    position: 'absolute', left: 14.4, top: 5.9, width: 1.6, height: 4.2,
    borderRadius: 1, transform: [{ rotate: '-8deg' }],
  },
  bar: { position: 'absolute', left: 12.6, top: 5.2, width: 5.6, height: 1.6, borderRadius: 1 },
});
