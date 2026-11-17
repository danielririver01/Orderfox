import type { PropsWithChildren } from 'react';
import { SafeAreaView, StyleSheet, Text, View } from 'react-native';

export { AppVersionGate } from './app-version-gate';

export const palette = {
  ink: '#171817',
  surface: '#232522',
  gold: '#D8B45A',
  paper: '#F5F2E9',
  muted: '#AAA99F',
} as const;

export function AppFrame({ title, children }: PropsWithChildren<{ title: string }>) {
  return (
    <SafeAreaView style={styles.safeArea}>
      <View style={styles.container}>
        <Text style={styles.brand}>VELZIA</Text>
        <Text accessibilityRole="header" style={styles.title}>{title}</Text>
        {children}
      </View>
    </SafeAreaView>
  );
}

export function StatusNote({ children }: PropsWithChildren) {
  return <Text style={styles.note}>{children}</Text>;
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: palette.ink },
  container: { flex: 1, justifyContent: 'center', padding: 28, gap: 14 },
  brand: { color: palette.gold, fontSize: 13, fontWeight: '800', letterSpacing: 4 },
  title: { color: palette.paper, fontSize: 30, fontWeight: '700' },
  note: { color: palette.muted, fontSize: 16, lineHeight: 24 },
});
