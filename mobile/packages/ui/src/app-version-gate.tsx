import Constants from 'expo-constants';
import { useCallback, useEffect, useState } from 'react';
import type { PropsWithChildren } from 'react';
import { ActivityIndicator, Linking, Pressable, StyleSheet, Text, View } from 'react-native';

import { marketplaceAppVersionApi, type MobileAppKey } from '@velzia/api-client';

/**
 * Gate de versión mínima (VLZ-53 [1.6], decisión M6 de ARQUITECTURA-MOVIL.md).
 *
 * El backend expone la versión mínima soportada por app; si el teléfono trae
 * una vieja, se muestra «actualiza para seguir». Así una versión nueva del
 * backend nunca rompe a la app vieja sin este mecanismo.
 *
 * **Falla abierto:** cualquier error de red o de configuración deja pasar la
 * app — un gate jamás puede inmovilizar un arranque que todavía funciona.
 * Solo bloquea cuando el servidor responde explícitamente `update_required`.
 */
type GateColors = {
  canvas: string; ink: string; muted: string; accentText: string;
  action: string; onAction: string; link: string;
};

export function AppVersionGate({ app, children, appearance }: PropsWithChildren<{
  app: MobileAppKey; appearance?: GateColors;
}>) {
  const [required, setRequired] = useState(false);
  const [storeUrl, setStoreUrl] = useState<string | null>(null);
  const [minVersion, setMinVersion] = useState('');

  const check = useCallback(() => {
    const version = Constants.expoConfig?.version ?? '1.0.0';
    let cancelled = false;
    marketplaceAppVersionApi
      .status(app, version)
      .then((status) => {
        if (cancelled) return;
        setRequired(status.update_required);
        setStoreUrl(status.store_url);
        setMinVersion(status.min_version);
      })
      .catch(() => undefined); // falla abierto
    return () => { cancelled = true; };
  }, [app]);

  useEffect(() => check(), [check]);

  if (!required) return <>{children}</>;

  const openStore = () => {
    if (storeUrl) void Linking.openURL(storeUrl).catch(() => undefined);
  };

  return (
    <View style={[styles.screen, appearance && { backgroundColor: appearance.canvas }]}>
      <Text style={[styles.brand, appearance && { color: appearance.accentText }]}>VELZIA</Text>
      <Text accessibilityRole="header" style={[styles.title, appearance && { color: appearance.ink }]}>Actualiza para seguir</Text>
      <Text style={[styles.body, appearance && { color: appearance.muted }]}>
        Tu versión ({Constants.expoConfig?.version ?? ''}) ya no es compatible
        {minVersion ? ` (mínima soportada: ${minVersion})` : ''}. Actualiza la app para seguir
        usando Velzia.
      </Text>
      {storeUrl ? (
        <Pressable accessibilityRole="button" onPress={openStore} style={[styles.button, appearance && { backgroundColor: appearance.action }]}>
          <Text style={[styles.buttonLabel, appearance && { color: appearance.onAction }]}>Actualizar ahora</Text>
        </Pressable>
      ) : (
        <View style={styles.retrying}>
          <ActivityIndicator color={appearance?.accentText ?? '#D8B45A'} />
          <Text style={[styles.body, appearance && { color: appearance.muted }]}>No hay enlace de tienda disponible. Reintentando…</Text>
        </View>
      )}
      <Pressable accessibilityRole="button" onPress={check} style={styles.retry}>
        <Text style={[styles.retryLabel, appearance && { color: appearance.link }]}>Reintentar</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: {
    flex: 1, backgroundColor: '#171817', justifyContent: 'center',
    padding: 28, gap: 14,
  },
  brand: { color: '#D8B45A', fontSize: 13, fontWeight: '800', letterSpacing: 4 },
  title: { color: '#F5F2E9', fontSize: 30, fontWeight: '700' },
  body: { color: '#AAA99F', fontSize: 16, lineHeight: 24 },
  button: {
    backgroundColor: '#D8B45A', borderRadius: 14, paddingVertical: 16,
    alignItems: 'center', marginTop: 8,
  },
  buttonLabel: { color: '#171817', fontSize: 16, fontWeight: '700' },
  retrying: { flexDirection: 'row', alignItems: 'center', gap: 10, marginTop: 8 },
  retry: { alignSelf: 'flex-start', paddingVertical: 8 },
  retryLabel: { color: '#D8B45A', fontSize: 15, fontWeight: '600' },
});
