import { useEffect, useRef } from 'react';
import { Animated, Easing, Platform, StyleSheet, View } from 'react-native';

const layers = [
  { source: require('../assets/steam/wisp-plume.png'), delay: 0, duration: 2900, peak: .42, drift: -4, rise: -32 },
  { source: require('../assets/steam/wisp-drift.png'), delay: 340, duration: 3300, peak: .26, drift: 5, rise: -38 },
  { source: require('../assets/steam/wisp-veil.png'), delay: 680, duration: 3700, peak: .16, drift: -6, rise: -28 },
] as const;

/** Se monta solo con producto visible/seleccionado y movimiento permitido. */
export function ProductSteam() {
  const values = useRef(layers.map(() => new Animated.Value(0))).current;
  useEffect(() => {
    const loops = layers.map((layer, index) => Animated.loop(Animated.sequence([
      Animated.delay(layer.delay),
      Animated.timing(values[index], { toValue: 1, duration: layer.duration, easing: Easing.linear,
        isInteraction: false, useNativeDriver: Platform.OS !== 'web' }),
    ])));
    loops.forEach(loop => loop.start());
    return () => { loops.forEach(loop => loop.stop()); values.forEach(value => value.setValue(0)); };
  }, [values]);
  return <View testID="product-steam" accessible={false} pointerEvents="none" style={StyleSheet.absoluteFill}>
    {layers.map((layer, index) => <Animated.Image key={index} source={layer.source} resizeMode="contain"
      style={[StyleSheet.absoluteFill, styles.layer, {
        opacity: values[index].interpolate({ inputRange: [0, .18, .62, 1], outputRange: [0, layer.peak, layer.peak * .65, 0] }),
        transform: [
          { translateY: values[index].interpolate({ inputRange: [0, 1], outputRange: [0, layer.rise] }) },
          { translateX: values[index].interpolate({ inputRange: [0, 1], outputRange: [0, layer.drift] }) },
          { scale: values[index].interpolate({ inputRange: [0, 1], outputRange: [.94, 1.16] }) },
        ],
      }]} />)}
  </View>;
}
const styles = StyleSheet.create({ layer: { top: -4, bottom: undefined, width: '100%', height: '65%' } });
