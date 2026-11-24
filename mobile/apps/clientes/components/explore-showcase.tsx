import type { Href } from 'expo-router';
import { Link, useFocusEffect } from 'expo-router';
import { useCallback, useEffect, useRef, useState } from 'react';
import {
  AccessibilityInfo, Animated, AppState, Easing, Platform, Pressable, StyleSheet, Text, View,
} from 'react-native';
import { colors } from '../lib/colors';
import { ProductPhoto } from './product-photo';
import { ProductSteam } from './product-steam';
import { useProductVisibility } from '../lib/use-product-visibility';

/**
 * Escenario destacado de Explorar.
 *
 * Reproduce el patrón observado en la referencia (iFood Hits): el contenedor, el
 * fondo, el título y la geometría se mantienen estables; el producto protagonista
 * se sustituye en el mismo sitio con una salida breve de escala/opacidad y una
 * entrada suave. No es un carrusel: no hay desplazamiento horizontal ni se
 * mueven banners completos.
 */

export type ShowcaseItem = {
  key: string;
  name: string;
  storeName: string;
  price: string;
  image?: string | null;
  href: Href;
  /** Selección explícita del escenario, nunca calculada por el nombre. */
  steam?: boolean;
};

export type ShowcaseTiming = {
  /** Tiempo que el producto permanece visible antes de cambiar. */
  hold: number;
  /** Duración de la entrada del siguiente producto. */
  enter: number;
  /** Duración de la salida del producto actual. */
  exit: number;
};

/** Punto de partida: ~3.5 s por producto, coherente con la referencia. */
export const SHOWCASE_TIMING: ShowcaseTiming = { hold: 2600, enter: 520, exit: 360 };

const NATIVE_DRIVER = Platform.OS !== 'web';
const bold = 'Plus Jakarta Sans Bold';
const regular = 'Plus Jakarta Sans';

export function ExploreShowcase({ items, timing = SHOWCASE_TIMING }: {
  items: ShowcaseItem[];
  timing?: ShowcaseTiming;
}) {
  const [index, setIndex] = useState(0);
  const [pressed, setPressed] = useState(false);
  const [focused, setFocused] = useState(false);
  const [appActive, setAppActive] = useState(AppState.currentState === 'active');
  const [reduceMotion, setReduceMotion] = useState(true);
  const progress = useRef(new Animated.Value(1)).current;
  const float = useRef(new Animated.Value(0)).current;
  const press = useRef(new Animated.Value(0)).current;
  const item = items[Math.min(index, items.length - 1)];
  const steamVisibility = useProductVisibility(!!item?.steam && !!item.image && focused && appActive && !reduceMotion);

  useFocusEffect(useCallback(() => {
    setFocused(true);
    return () => setFocused(false);
  }, []));

  useEffect(() => {
    const subscription = AppState.addEventListener('change', state => setAppActive(state === 'active'));
    return () => subscription.remove();
  }, []);

  useEffect(() => {
    let mounted = true;
    AccessibilityInfo.isReduceMotionEnabled().then(
      value => { if (mounted) setReduceMotion(value); },
      () => {},
    );
    const subscription = AccessibilityInfo.addEventListener('reduceMotionChanged', setReduceMotion);
    return () => { mounted = false; subscription.remove(); };
  }, []);

  // Al cambiar la selección de productos, el escenario vuelve a su estado estable.
  useEffect(() => {
    setIndex(0);
    progress.setValue(1);
  }, [items, progress]);

  const cycle = focused && appActive && !pressed && !reduceMotion && items.length > 1;

  useEffect(() => {
    if (!cycle) return;
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;

    const enter = Animated.timing(progress, {
      toValue: 1, duration: timing.enter, easing: Easing.out(Easing.cubic), useNativeDriver: NATIVE_DRIVER,
    });
    const exit = Animated.timing(progress, {
      toValue: 0, duration: timing.exit, easing: Easing.in(Easing.cubic), useNativeDriver: NATIVE_DRIVER,
    });

    const step = () => {
      exit.start(({ finished }) => {
        if (!finished || cancelled) return;
        setIndex(current => (current + 1) % items.length);
        enter.start(({ finished: entered }) => {
          if (!entered || cancelled) return;
          timer = setTimeout(step, timing.hold);
        });
      });
    };

    timer = setTimeout(step, timing.hold);
    return () => {
      cancelled = true;
      if (timer) clearTimeout(timer);
      progress.stopAnimation();
      // Deja la composición completamente visible mientras está pausada.
      progress.setValue(1);
    };
  }, [cycle, items.length, progress, timing]);

  // Movimiento ambiental muy leve, solo con la pantalla activa y sin movimiento reducido.
  useEffect(() => {
    if (!focused || !appActive || reduceMotion) { float.setValue(0); return; }
    const loop = Animated.loop(Animated.sequence([
      Animated.timing(float, { toValue: 1, duration: 3200, easing: Easing.inOut(Easing.quad), useNativeDriver: NATIVE_DRIVER }),
      Animated.timing(float, { toValue: 0, duration: 3200, easing: Easing.inOut(Easing.quad), useNativeDriver: NATIVE_DRIVER }),
    ]));
    loop.start();
    return () => { loop.stop(); float.setValue(0); };
  }, [appActive, float, focused, reduceMotion]);

  function setPress(to: number) {
    Animated.timing(press, {
      toValue: to, duration: 220, easing: Easing.out(Easing.quad), useNativeDriver: NATIVE_DRIVER,
    }).start();
  }

  if (items.length === 0) return null;

  const copyShift = progress.interpolate({ inputRange: [0, 1], outputRange: [16, 0] });
  const scale = progress.interpolate({ inputRange: [0, 1], outputRange: [0.86, 1] });
  const rotate = progress.interpolate({ inputRange: [0, 1], outputRange: ['-6deg', '0deg'] });
  const productX = press.interpolate({ inputRange: [0, 1], outputRange: [0, -5] });
  const haloX = press.interpolate({ inputRange: [0, 1], outputRange: [0, 7] });
  const floatY = float.interpolate({ inputRange: [0, 1], outputRange: [0, -5] });

  return <Link href={item.href} asChild>
    <Pressable accessibilityRole="link"
      accessibilityLabel={`Destacado: ${item.name}, ${item.storeName}, ${item.price}`}
      onPressIn={() => { setPressed(true); setPress(1); }}
      onPressOut={() => { setPressed(false); setPress(0); }}
      style={styles.card}>
      <Animated.View accessible={false} pointerEvents="none"
        style={[styles.halo, { transform: [{ translateX: haloX }] }]} />
      <View accessible={false} pointerEvents="none" style={styles.ring} />

      <View style={styles.copy}>
        <View style={styles.kickerRow}>
          <View accessible={false} style={styles.kickerDot} />
          <Text style={styles.kicker}>DESTACADO</Text>
        </View>
        <Text style={styles.title}>Para{'\n'}antojarte</Text>
        <Animated.View style={[styles.meta, { opacity: progress, transform: [{ translateY: copyShift }] }]}>
          <Text numberOfLines={2} style={styles.name}>{item.name}</Text>
          <Text numberOfLines={1} style={styles.store}>{item.storeName} · {item.price}</Text>
        </Animated.View>
        <View accessible={false} style={styles.cta}>
          <Text style={styles.ctaText}>Ver</Text>
          <Text style={styles.ctaChevron}>›</Text>
        </View>
      </View>

      <Animated.View accessible={false} pointerEvents="none"
        style={[styles.medallionSlot, { opacity: progress, transform: [{ translateX: productX }, { translateY: floatY }] }]}>
        <Animated.View style={[styles.medallion, { transform: [{ scale }, { rotate }] }]}>
          <View ref={steamVisibility.ref} collapsable={false} testID="showcase-product-circle" style={styles.photoFrame}>
            <ProductPhoto photo={item.image} style={styles.photo} />
            {steamVisibility.visible && <View testID="steam-envelope" pointerEvents="none" accessible={false} style={styles.steamEnvelope}>
              <ProductSteam key={item.key} />
            </View>}
          </View>
        </Animated.View>
      </Animated.View>
    </Pressable>
  </Link>;
}

const styles = StyleSheet.create({
  card: {
    height: 210, borderRadius: 22, backgroundColor: colors.neutral, overflow: 'hidden',
    flexDirection: 'row', alignItems: 'center', paddingVertical: 16, paddingLeft: 16,
    marginTop: 2, marginBottom: 4,
  },
  halo: {
    position: 'absolute', width: 204, height: 204, borderRadius: 102,
    right: -18, top: 3, backgroundColor: colors.surface, opacity: 0.92,
  },
  ring: {
    position: 'absolute', width: 180, height: 180, borderRadius: 90,
    right: -6, top: 15, borderWidth: 1, borderColor: colors.border,
  },
  copy: { flex: 1, maxWidth: '56%', height: '100%', justifyContent: 'space-between' },
  kickerRow: { flexDirection: 'row', alignItems: 'center', gap: 5 },
  kickerDot: { width: 5, height: 5, borderRadius: 3, backgroundColor: colors.accent },
  kicker: { color: colors.muted, fontFamily: bold, fontSize: 10, letterSpacing: 1.2 },
  title: { color: colors.ink, fontFamily: bold, fontSize: 23, lineHeight: 27, letterSpacing: -0.3 },
  meta: { height: 46, justifyContent: 'flex-start' },
  name: { color: colors.ink, fontFamily: bold, fontSize: 13, lineHeight: 17 },
  store: { color: colors.muted, fontFamily: regular, fontSize: 11, lineHeight: 15, marginTop: 1 },
  cta: {
    alignSelf: 'flex-start', height: 32, paddingLeft: 13, paddingRight: 9, borderRadius: 16,
    flexDirection: 'row', alignItems: 'center', gap: 4, backgroundColor: colors.action,
  },
  ctaText: { color: colors.onAction, fontFamily: bold, fontSize: 12 },
  ctaChevron: { color: colors.onAction, fontSize: 16, lineHeight: 18, marginTop: -1 },
  medallionSlot: {
    position: 'absolute', right: 8, top: 0, bottom: 0, justifyContent: 'center',
    width: 152, alignItems: 'center',
  },
  medallion: {
    width: 136, height: 136, borderRadius: 68, padding: 5, backgroundColor: colors.surface,
    borderWidth: 1, borderColor: colors.border,
    shadowColor: colors.shadow, shadowOpacity: 0.16, shadowRadius: 12, shadowOffset: { width: 0, height: 6 },
    elevation: 4,
  },
  photo: { width: '100%', height: '100%', borderRadius: 63 },
  photoFrame: { width: '100%', height: '100%', borderRadius: 63, overflow: 'visible' },
  steamEnvelope: { position: 'absolute', top: -12, bottom: -12, left: -12, right: -12,
    borderRadius: '50%', overflow: 'hidden' },
});
