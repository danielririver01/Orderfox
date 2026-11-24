import type { ReactNode } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import type { StyleProp, ViewStyle } from 'react-native';
import { bold, colors } from './discovery-ui';
import { ProductPhoto } from './product-photo';
import { StoreBadge } from './store-badge';

/**
 * Marco de foto del patrón de tarjeta de producto: 4:3 por defecto, esquinas de
 * 16 px, inicial del producto como respaldo y badge del comercio sobre la foto.
 * Los resultados de producto de Buscar piden `aspectRatio={1}` (decisión
 * 2026-11-23); los carruseles conservan 4:3.
 * Los controles flotantes (agregar, corazón) se pasan como hijos.
 */
export function ProductPhotoFrame({ photo, name, storeName, style, children, aspectRatio = 4 / 3 }: {
  photo?: string | null;
  name: string;
  storeName?: string;
  style?: StyleProp<ViewStyle>;
  children?: ReactNode;
  aspectRatio?: number;
}) {
  return <View style={[styles.frame, { aspectRatio }, style]}>
    <Text accessible={false} numberOfLines={1} style={styles.initial}>{name.trim().charAt(0).toUpperCase()}</Text>
    <ProductPhoto photo={photo} fallback={false} style={styles.photo} />
    {!!storeName && <StoreBadge name={storeName} />}
    {children}
  </View>;
}

const styles = StyleSheet.create({
  frame: {
    width: '100%', borderRadius: 16, overflow: 'hidden',
    backgroundColor: colors.neutral, alignItems: 'center', justifyContent: 'center',
  },
  initial: { position: 'absolute', color: colors.muted, fontFamily: bold, fontSize: 26 },
  photo: { width: '100%', height: '100%' },
});
