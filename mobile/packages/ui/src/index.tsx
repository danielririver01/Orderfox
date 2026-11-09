import type { PropsWithChildren } from 'react';
import { SafeAreaView, StyleSheet, Text, View } from 'react-native';

/**
 * Scaffold placeholder only. Deliberately un-styled: no palette, no typography
 * scale, no brand treatment. Visual design comes from the approved designs, not
 * from here.
 */
export function AppFrame({ title, children }: PropsWithChildren<{ title: string }>) {
  return (
    <SafeAreaView style={styles.safeArea}>
      <View style={styles.container}>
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
  safeArea: { flex: 1 },
  container: { flex: 1, justifyContent: 'center', padding: 24, gap: 12 },
  title: { fontSize: 20 },
  note: { fontSize: 15 },
});
