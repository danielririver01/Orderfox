import { ActivityIndicator, Image, Pressable, StyleSheet, Text, View } from 'react-native';
import type { ImageSourcePropType } from 'react-native';
import { bold, colors } from './discovery-ui';

export function SectionState({ title, detail, action, onAction, illustration, busy = false }: {
  title: string;
  detail?: string;
  action?: string;
  onAction?: () => void;
  busy?: boolean;
  illustration?: ImageSourcePropType;
}) {
  return <View style={styles.card}>
    {illustration && <Image accessible={false} source={illustration} resizeMode="contain" style={styles.illustration} />}
    {busy && <ActivityIndicator color={colors.accent} />}
    <View style={styles.copy} accessibilityLiveRegion="polite">
      <Text style={styles.title}>{title}</Text>
      {detail && <Text style={styles.detail}>{detail}</Text>}
    </View>
    {action && onAction && <Pressable accessibilityRole="button" style={styles.action} onPress={onAction}>
      <Text style={styles.actionText}>{action}</Text>
    </Pressable>}
  </View>;
}

const styles = StyleSheet.create({
  card: { padding: 16, gap: 8, backgroundColor: colors.surface, borderRadius: 16,
    borderWidth: StyleSheet.hairlineWidth, borderColor: colors.border, alignItems: 'flex-start' },
  illustration: { width: 112, height: 72, alignSelf: 'center' },
  copy: { gap: 4 },
  title: { fontFamily: bold, color: colors.ink, fontSize: 15 },
  detail: { fontFamily: 'Plus Jakarta Sans', color: colors.muted, fontSize: 13, lineHeight: 19 },
  action: { minHeight: 44, justifyContent: 'center', paddingHorizontal: 14,
    borderRadius: 22, backgroundColor: colors.neutral },
  actionText: { fontFamily: bold, color: colors.link, fontSize: 13 },
});
