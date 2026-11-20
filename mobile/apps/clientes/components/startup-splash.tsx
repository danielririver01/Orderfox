import { useFonts } from 'expo-font';
import * as SplashScreen from 'expo-splash-screen';
import { useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { Animated, Image, Platform, StyleSheet, View } from 'react-native';

if (Platform.OS !== 'web') {
  void SplashScreen.preventAutoHideAsync().catch(() => undefined);
}

export function StartupSplash({ children }: { children: ReactNode }) {
  const [fontsLoaded, fontError] = useFonts({
    'Plus Jakarta Sans': require('../assets/PlusJakartaSans-Regular.ttf'),
    'Plus Jakarta Sans Bold': require('../assets/PlusJakartaSans-Bold.ttf'),
  });
  const [artSettled, setArtSettled] = useState(false);
  const [laidOut, setLaidOut] = useState(false);
  const [contentLaidOut, setContentLaidOut] = useState(false);
  const [visible, setVisible] = useState(true);
  const opacity = useRef(new Animated.Value(1)).current;
  const nativeHidden = useRef(false);
  const ready = artSettled && (fontsLoaded || !!fontError);

  useEffect(() => {
    if (!laidOut || nativeHidden.current || !artSettled) return;
    nativeHidden.current = true;
    if (Platform.OS !== 'web') void SplashScreen.hideAsync().catch(() => undefined);
  }, [artSettled, laidOut]);

  useEffect(() => {
    if (!contentLaidOut) return;
    const fade = Animated.timing(opacity, {
      toValue: 0, duration: 140, useNativeDriver: Platform.OS !== 'web',
    });
    fade.start(({ finished }) => { if (finished) setVisible(false); });
    return () => fade.stop();
  }, [contentLaidOut, opacity]);

  return <View style={styles.root} onLayout={() => setLaidOut(true)}>
    <View style={styles.content}
      importantForAccessibility={visible ? 'no-hide-descendants' : 'auto'} accessibilityElementsHidden={visible}>
      {ready && <View style={styles.content} onLayout={() => setContentLaidOut(true)}>{children}</View>}
    </View>
    {visible && <Animated.View style={[styles.overlay, { opacity }]} pointerEvents="none"
      accessible={!ready} accessibilityLabel={!ready ? 'Cargando Velzia GO' : undefined}
      accessibilityState={{ busy: !ready }}>
      <Image source={require('../assets/splash-approved.png')} style={styles.art} resizeMode="contain"
        accessible={false} fadeDuration={0}
        onLoadEnd={() => setArtSettled(true)} onError={() => setArtSettled(true)} />
    </Animated.View>}
  </View>;
}

const cream = '#faf2ea';
const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: cream },
  content: { flex: 1 },
  overlay: { ...StyleSheet.absoluteFill, backgroundColor: cream },
  art: { width: '100%', height: '100%' },
});


