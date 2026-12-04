import { useFonts } from 'expo-font';
import type { ComponentRef, PropsWithChildren } from 'react';
import { createContext, useCallback, useContext, useLayoutEffect, useRef } from 'react';
import { ActivityIndicator, Platform, SafeAreaView, ScrollView, StatusBar, StyleSheet, Text, View } from 'react-native';
import { operationsColors as c, operationsType as t } from './operations-theme';

const ResetScrollContext = createContext<(() => void) | null>(null);

/** Un paso nuevo empieza arriba, también cuando el formulario anterior era largo. */
export function useOperationsScrollReset(step: string) {
  const reset = useContext(ResetScrollContext);
  useLayoutEffect(() => { reset?.(); }, [step, reset]);
}

export function OperationsShell({ product, children }: PropsWithChildren<{ product: 'hub' | 'rider' }>) {
  const scroll = useRef<ComponentRef<typeof ScrollView>>(null), resetPending = useRef(false);
  const resetScroll = useCallback(() => {
    resetPending.current = true;
    scroll.current?.scrollTo({ y: 0, animated: false });
  }, []);
  const [fontsLoaded, fontError] = useFonts({
    'Operations Jakarta': require('../assets/operations/PlusJakartaSans-Regular.ttf'),
    'Operations Jakarta Bold': require('../assets/operations/PlusJakartaSans-Bold.ttf'),
  });
  const dark = product === 'rider';
  if (!fontsLoaded && !fontError) return <SafeAreaView style={[styles.safe, styles.center, dark && styles.dark]}>
    <ActivityIndicator accessibilityLabel={`Cargando Velzia ${product}`} color={dark ? c.lime : c.graphite} />
  </SafeAreaView>;
  return <SafeAreaView style={[styles.safe, Platform.OS === 'android' && styles.androidSafe, dark && styles.dark]}>
    <StatusBar barStyle={dark ? 'light-content' : 'dark-content'} />
    <ScrollView ref={scroll} contentContainerStyle={styles.scroll} keyboardShouldPersistTaps="handled"
      onContentSizeChange={() => {
        if (resetPending.current) { resetPending.current = false; scroll.current?.scrollTo({ y: 0, animated: false }); }
      }}>
      <ResetScrollContext.Provider value={resetScroll}>
      <View style={[styles.page, dark && styles.dark]}>
        <View style={styles.header}>
          <View accessibilityLabel={`Velzia ${product}`} style={styles.brand}>
            <Text style={[styles.wordmark, dark && styles.onDark]}>velzia</Text>
            <Text style={styles.tag}>{product}</Text>
          </View>
          <Text style={[styles.context, dark && styles.mutedDark]}>{dark ? 'Tu espacio' : 'Privado'}</Text>
        </View>
        {children}
      </View>
      </ResetScrollContext.Provider>
    </ScrollView>
  </SafeAreaView>;
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: c.white }, dark: { backgroundColor: c.graphite },
  center: { alignItems: 'center', justifyContent: 'center' }, androidSafe: { paddingTop: StatusBar.currentHeight ?? 0, paddingBottom: 24 },
  scroll: { flexGrow: 1, alignItems: 'center' }, page: { width: '100%', maxWidth: 430, flexGrow: 1, paddingBottom: 24 },
  header: { paddingHorizontal: 24, paddingTop: 20, paddingBottom: 22, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  brand: { flexDirection: 'row', gap: 7, alignItems: 'center' },
  wordmark: { color: c.graphite, fontFamily: t.bold, fontSize: 29, letterSpacing: -1.8 },
  tag: { backgroundColor: c.lime, color: c.graphite, fontFamily: t.bold, fontSize: 11, paddingVertical: 4, paddingHorizontal: 7, borderRadius: 6, overflow: 'hidden', marginTop: 4 },
  context: { color: c.muted, fontFamily: t.regular, fontSize: 11 },
  onDark: { color: c.onDark }, mutedDark: { color: c.mutedDark },
});
