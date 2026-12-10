import { StyleSheet, Text, View } from 'react-native';
import { operationsColors as c } from '@velzia/ui/src/operations-theme';

/** Equivalentes nativos de los iconos decorativos aprobados; sin fuente web ni SDK. */
export function MPIcon({ name, color = c.green }: { name: 'link' | 'unlink' | 'check' | 'shield' | 'receipt' | 'waiting'; color?: string }) {
  return <View accessible={false} accessibilityElementsHidden importantForAccessibility="no-hide-descendants" style={s.space}>
    {name === 'link' ? <View style={s.chain}>
      <View style={[s.capsule, s.left, { borderColor: color }]} /><View style={[s.capsule, s.right, { borderColor: color }]} /><View style={[s.bridge, { backgroundColor: color }]} />
    </View> : name === 'unlink' ? <View style={s.chain}>
      <View style={[s.capsule, s.leftBroken, { borderColor: color }]} /><View style={[s.capsule, s.rightBroken, { borderColor: color }]} /><View style={[s.slash, { backgroundColor: color }]} />
    </View> : name === 'shield' ? <View style={[s.shield, { borderColor: color }]} />
      : name === 'receipt' ? <View style={[s.receipt, { borderColor: color }]}>{[1, 2, 3].map(row => <View key={row} style={[s.line, { backgroundColor: color }]} />)}</View>
      : <Text style={[s.mark, { color }]}>{name === 'check' ? '✓' : '…'}</Text>}
  </View>;
}
const s = StyleSheet.create({
  space: { width: 25, height: 27, alignItems: 'center', justifyContent: 'center' },
  chain: { width: 25, height: 21 }, capsule: { position: 'absolute', width: 16, height: 11, borderWidth: 1.7, borderRadius: 7, top: 5 },
  left: { left: 0 }, right: { right: 0 }, bridge: { position: 'absolute', width: 11, height: 1.7, left: 7, top: 9.5 },
  leftBroken: { left: 0, transform: [{ rotate: '-25deg' }] }, rightBroken: { right: 0, transform: [{ rotate: '25deg' }] },
  slash: { position: 'absolute', width: 29, height: 2, borderRadius: 1, left: -2, top: 9.5, transform: [{ rotate: '-45deg' }] },
  shield: { width: 17, height: 21, borderWidth: 1.6, borderTopLeftRadius: 4, borderTopRightRadius: 4, borderBottomLeftRadius: 10, borderBottomRightRadius: 10, transform: [{ rotate: '-5deg' }] },
  receipt: { width: 17, height: 21, borderWidth: 1.5, padding: 3, gap: 3, borderRadius: 1 }, line: { width: 8, height: 1 },
  mark: { fontSize: 24, fontWeight: '600', lineHeight: 28 },
});
