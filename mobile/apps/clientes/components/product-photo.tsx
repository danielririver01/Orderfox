import { apiBaseUrl } from '@velzia/api-client';
import { useState } from 'react';
import { Image, StyleSheet, View } from 'react-native';
import type { ImageStyle, StyleProp } from 'react-native';
import { colors } from './discovery-ui';

const styles = StyleSheet.create({
  square: { width: 46, height: 46, borderRadius: 9, backgroundColor: colors.neutral },
});

function resolvePhoto(photo?: string | null) {
  if (!photo) return null;
  try {
    const url = new URL(photo, apiBaseUrl() + '/');
    return ['http:', 'https:'].includes(url.protocol) ? url.href : null;
  } catch {
    return null;
  }
}

export function ProductPhoto({ photo, style, fallback = true }: {
  photo?: string | null; style?: StyleProp<ImageStyle>; fallback?: boolean;
}) {
  const [failed, setFailed] = useState<string | null>(null);
  const uri = resolvePhoto(photo);
  return uri && failed !== uri
    ? <Image accessible={false} source={{ uri }} resizeMode="cover" style={[styles.square, style]} onError={() => setFailed(uri)} />
    : fallback ? <View style={[styles.square, style]} /> : null;
}
