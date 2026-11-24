import { StyleSheet, View } from 'react-native';

/** Degradado con primitives RN existentes; no altera la fotografía ni añade librerías. */
export function PhotoShade({ direction = 'bottom' }: { direction?: 'bottom' | 'left' | 'top' }) {
  const horizontal = direction === 'left';
  const top = direction === 'top';
  return <View pointerEvents="none" accessible={false}
    style={[styles.shade, { height: horizontal ? '100%' : top ? '30%' : '58%',
      ...(top ? { top: 0, bottom: undefined } : {}), flexDirection: horizontal ? 'row' : 'column' }]}>
    {Array.from({ length: 28 }, (_, index) => {
      const fraction = index / 27;
      const opacity = top ? 1 - fraction : horizontal ? .82 * Math.max(0, 1 - fraction / .9) : .72 * fraction;
      const rgb = top ? '41,41,39' : '16,16,15';
      return <View key={index} style={{ flex: 1, backgroundColor: `rgba(${rgb},${opacity.toFixed(3)})` }} />;
    })}
  </View>;
}
const styles = StyleSheet.create({ shade: { position: 'absolute', left: 0, right: 0, bottom: 0 } });
