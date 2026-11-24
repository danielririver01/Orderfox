import { useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View, useWindowDimensions } from 'react-native';
import { useRouter } from 'expo-router';
import type { EditorialItem } from '../lib/home-promotions';
import { colors } from '../lib/colors';
import { ProductPhoto } from './product-photo';
import { PhotoShade } from './photo-shade';

/** Foto editorial 3:4, título breve y toda la superficie pulsable. */
type EditorialVariant = 'compact' | 'discovery';
export function EditorialCard({ item, width = 140, variant = 'compact' }: {
  item: EditorialItem; width?: number; variant?: EditorialVariant;
}) {
  const router = useRouter();
  const large = variant === 'discovery';
  return <Pressable testID="editorial-card" accessibilityRole="link" accessibilityLabel={item.title}
    onPress={() => router.push(item.href)} style={[styles.card, large && styles.largeCard, { width }]}>
    {large ? <View style={styles.largePhoto}>
      <ProductPhoto photo={item.photo} style={styles.photo} fallback={false} />
      <PhotoShade direction="top" />
    </View> : <>
      <ProductPhoto photo={item.photo} style={styles.photo} fallback={false} />
      <PhotoShade />
    </>}
    <Text numberOfLines={2} style={[styles.title, large && styles.largeTitle]}>{item.title}</Text>
  </Pressable>;
}

export function EditorialRail({ items, title, variant = 'compact', testID = 'home-editorial-section' }: {
  items: readonly EditorialItem[]; title: string; variant?: EditorialVariant; testID?: string;
}) {
  const { width } = useWindowDimensions();
  const [available, setAvailable] = useState(Math.min(width, 460) - 32);
  if (items.length === 0) return null;
  const cardWidth = variant === 'discovery' ? available * .8 : available >= 400 ? 150 : Math.min(140, available);
  return <View testID={testID} style={styles.section}
    onLayout={event => setAvailable(event.nativeEvent.layout.width)}>
    <Text accessibilityRole="header" style={styles.heading}>{title}</Text>
    <ScrollView testID="editorial-rail" horizontal showsHorizontalScrollIndicator={false}
      accessibilityLabel={title} contentContainerStyle={styles.rail}>
      {items.map(item => <EditorialCard key={item.id} item={item} width={cardWidth} variant={variant} />)}
    </ScrollView>
  </View>;
}
const styles = StyleSheet.create({
  section: { gap: 12 },
  heading: { color: colors.ink, fontFamily: 'Plus Jakarta Sans Bold', fontSize: 21, lineHeight: 26 },
  rail: { gap: 12, paddingBottom: 2 },
  card: { aspectRatio: 3 / 4, borderRadius: 20, overflow: 'hidden', backgroundColor: colors.promo },
  largeCard: { borderRadius: 24 },
  largePhoto: { position: 'absolute', left: 0, right: 0, bottom: 0, height: '78%' },
  photo: { ...StyleSheet.absoluteFill, width: '100%', height: '100%', borderRadius: 0 },
  title: { position: 'absolute', bottom: 14, left: 12, right: 12, color: colors.surface,
    fontFamily: 'Plus Jakarta Sans Bold', fontSize: 17, lineHeight: 22 },
  largeTitle: { top: 22, bottom: undefined, left: 18, right: 18, textAlign: 'center', fontSize: 22, lineHeight: 27 },
});
