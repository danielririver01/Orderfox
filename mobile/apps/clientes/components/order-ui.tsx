import { Link } from 'expo-router';
import { useFonts } from 'expo-font';
import type { ReactNode } from 'react';
import { Pressable, ScrollView, StatusBar, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { bold, BottomNavigation, colors } from './discovery-ui';

export const orderStyles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.canvas },
  column: { width: '100%', maxWidth: 420, alignSelf: 'center', paddingHorizontal: 16 },
  content: { paddingTop: 24, paddingBottom: 32, gap: 20 },
  titleRow: { flexDirection: 'row', alignItems: 'center', gap: 12 },
  back: { width: 44, height: 44, borderRadius: 22, backgroundColor: colors.surface,
    alignItems: 'center', justifyContent: 'center' },
  backLabel: { color: colors.ink, fontSize: 24 },
  title: { color: colors.ink, fontFamily: bold, fontSize: 25, flexShrink: 1 },
  subtitle: { color: colors.muted, fontFamily: 'Plus Jakarta Sans', fontSize: 14, lineHeight: 21 },
  sectionTitle: { color: colors.ink, fontFamily: bold, fontSize: 19 },
  card: { backgroundColor: colors.surface, borderRadius: 20, padding: 18, gap: 12 },
  cardTitle: { color: colors.ink, fontFamily: bold, fontSize: 16, lineHeight: 23 },
  body: { color: colors.ink, fontFamily: 'Plus Jakarta Sans', fontSize: 14, lineHeight: 21 },
  muted: { color: colors.muted, fontFamily: 'Plus Jakarta Sans', fontSize: 13, lineHeight: 19 },
  notice: { backgroundColor: colors.surface, borderRadius: 16, padding: 16,
    color: colors.muted, fontFamily: 'Plus Jakarta Sans', fontSize: 14, lineHeight: 21 },
  action: { minHeight: 48, paddingHorizontal: 18, borderRadius: 24, backgroundColor: colors.action,
    alignItems: 'center', justifyContent: 'center' },
  actionText: { color: colors.surface, fontFamily: bold, fontSize: 14 },
  secondaryAction: { minHeight: 44, paddingHorizontal: 16, borderRadius: 22,
    backgroundColor: colors.neutral, alignItems: 'center', justifyContent: 'center' },
  secondaryText: { color: colors.ink, fontFamily: bold, fontSize: 13 },
});

export function OrderScreen({ title, back = false, ordersSection = true, footer, children }: {
  title: string;
  back?: boolean;
  ordersSection?: boolean;
  footer?: ReactNode;
  children: ReactNode;
}) {
  useFonts({
    'Plus Jakarta Sans': require('../assets/PlusJakartaSans-Regular.ttf'),
    'Plus Jakarta Sans Bold': require('../assets/PlusJakartaSans-Bold.ttf'),
  });

  return <SafeAreaView edges={['top', 'left', 'right']} style={orderStyles.screen}>
    <StatusBar barStyle="dark-content" />
    <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={[orderStyles.column, orderStyles.content]}>
      <View style={orderStyles.titleRow}>
        {back ? <Link href="/pedidos" dismissTo asChild>
          <Pressable accessibilityRole="link" accessibilityLabel="Volver a pedidos" style={orderStyles.back}>
            <Text style={orderStyles.backLabel}>‹</Text>
          </Pressable>
        </Link> : null}
        <Text accessibilityRole="header" style={orderStyles.title}>{title}</Text>
      </View>
      {children}
    </ScrollView>
    {footer}
    <BottomNavigation current={ordersSection ? 'pedidos' : undefined} />
  </SafeAreaView>;
}
