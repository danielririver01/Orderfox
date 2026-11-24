import { useLayoutEffect, useRef, useState } from 'react';
import type { ComponentRef } from 'react';
import { Platform, Pressable, ScrollView, StyleSheet, Text, View, useWindowDimensions } from 'react-native';
import type { NativeScrollEvent, NativeSyntheticEvent } from 'react-native';
import { useRouter } from 'expo-router';
import type { PromoSlides } from '../lib/home-promotions';
import { colors } from '../lib/colors';
import { ProductPhoto } from './product-photo';
import { PhotoShade } from './photo-shade';

/** Tarjetas independientes 5:4; el siguiente contenido queda parcialmente visible. */
export function PromoCarousel({ slides }: { slides: PromoSlides }) {
  const router = useRouter();
  const { width } = useWindowDimensions();
  const [pageWidth, setPageWidth] = useState(Math.max(1, Math.min(width, 460) - 32));
  const cardWidth = pageWidth * .84;
  const step = cardWidth + 12;
  const [active, setActive] = useState(0);
  const current = useRef(0);
  const repositioning = useRef(false);
  const pager = useRef<ComponentRef<typeof ScrollView>>(null);

  useLayoutEffect(() => {
    repositioning.current = true;
    pager.current?.scrollTo({ x: current.current * step, animated: false });
    const frame = requestAnimationFrame(() => { repositioning.current = false; });
    return () => cancelAnimationFrame(frame);
  }, [step]);

  function scroll(event: NativeSyntheticEvent<NativeScrollEvent>) {
    if (repositioning.current || Math.abs(event.nativeEvent.layoutMeasurement.width - pageWidth) > 1) return;
    const next = Math.max(0, Math.min(slides.length - 1, Math.round(event.nativeEvent.contentOffset.x / step)));
    current.current = next;
    setActive(next);
  }

  function go(index: number) {
    current.current = index;
    setActive(index);
    pager.current?.scrollTo({ x: index * step, animated: true });
  }

  return <View testID="home-promo-section" onLayout={event => {
    const next = event.nativeEvent.layout.width;
    if (next > 0 && Math.abs(next - pageWidth) > .5) { repositioning.current = true; setPageWidth(next); }
  }}>
    <ScrollView ref={pager} testID="home-promo-carousel" accessibilityLabel="Campañas de Velzia"
      horizontal pagingEnabled={Platform.OS === 'web'} snapToInterval={step} snapToAlignment="start" disableIntervalMomentum
      decelerationRate="fast" bounces={false} overScrollMode="never" showsHorizontalScrollIndicator={false}
      onScroll={scroll} scrollEventThrottle={16} style={[styles.pager, { height: cardWidth * .8 }]}
      contentContainerStyle={[styles.rail, { paddingRight: pageWidth - cardWidth }]}>
      {slides.map(slide => <Pressable key={slide.id} testID="home-promo-slide"
        accessibilityRole="link" accessibilityLabel={`${slide.action}: ${slide.title}`}
        onPress={() => router.push(slide.href)}
        style={[styles.card, { width: cardWidth }, !slide.photo && styles.withoutPhoto]}>
        <ProductPhoto photo={slide.photo} style={styles.photo} fallback={false} />
        {!!slide.photo && <PhotoShade />}
        <View style={styles.copy}>
          <Text style={[styles.label, !slide.photo && styles.dark]}>{slide.label}</Text>
          <Text numberOfLines={2} style={[styles.title, !slide.photo && styles.dark]}>{slide.title}</Text>
        </View>
      </Pressable>)}
    </ScrollView>
    <View style={styles.positions}>
      {slides.map((slide, index) => <Pressable key={slide.id} accessibilityRole="button"
        accessibilityLabel={`Ver tarjeta ${index + 1} de ${slides.length}`} accessibilityState={{ selected: index === active }}
        aria-pressed={index === active} onPress={() => go(index)} style={styles.position}>
        <View style={[styles.dot, index === active && styles.activeDot]} />
      </Pressable>)}
    </View>
  </View>;
}
const styles = StyleSheet.create({
  pager: { width: '100%' },
  rail: { gap: 12 },
  card: { aspectRatio: 5 / 4, borderRadius: 16, overflow: 'hidden', backgroundColor: colors.promo },
  withoutPhoto: { backgroundColor: colors.neutral },
  photo: { ...StyleSheet.absoluteFill, width: '100%', height: '100%', borderRadius: 0 },
  copy: { height: '100%', padding: 18, alignItems: 'flex-start', justifyContent: 'flex-end' },
  label: { color: colors.surface, fontFamily: 'Plus Jakarta Sans Bold', fontSize: 10, lineHeight: 13, marginBottom: 4 },
  title: { color: colors.surface, fontFamily: 'Plus Jakarta Sans Bold', fontSize: 23, lineHeight: 27 },
  dark: { color: colors.ink },
  positions: { height: 24, flexDirection: 'row', alignItems: 'center', justifyContent: 'center' },
  position: { width: 36, height: 24, alignItems: 'center', justifyContent: 'center' },
  dot: { width: 5, height: 5, borderRadius: 3, backgroundColor: colors.border },
  activeDot: { backgroundColor: colors.ink },
});
