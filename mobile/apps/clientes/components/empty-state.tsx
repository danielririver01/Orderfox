import type { ImageSourcePropType, ImageStyle } from 'react-native';
import { Image, Pressable, StyleSheet, Text, View } from 'react-native';
import { bold, colors } from './discovery-ui';

export function EmptyState({ illustration, illustrationStyle, title, description, action }: {
  illustration?: ImageSourcePropType;
  illustrationStyle?: ImageStyle;
  title: string;
  description: string;
  action?: { label: string; onPress: () => void };
}) {
  return <View style={styles.content}>
    {illustration && <Image source={illustration} accessible={false} resizeMode="contain"
      style={[styles.illustration, illustrationStyle]} />}
    <Text accessibilityRole="header" style={styles.title}>{title}</Text>
    <Text style={styles.description}>{description}</Text>
    {action && <Pressable accessibilityRole="button" onPress={action.onPress} style={styles.action}>
      <Text style={styles.actionText}>{action.label}</Text>
    </Pressable>}
  </View>;
}

const styles = StyleSheet.create({
  content: { alignItems: 'center', gap: 10 },
  illustration: { width: '100%', maxWidth: 256, height: 256 },
  title: { fontFamily: bold, color: colors.ink, fontSize: 24, textAlign: 'center' },
  description: { fontFamily: 'Plus Jakarta Sans', color: colors.muted, fontSize: 15,
    lineHeight: 22, textAlign: 'center', maxWidth: 290 },
  action: { marginTop: 12, minHeight: 48, justifyContent: 'center', alignItems: 'center',
    borderRadius: 24, backgroundColor: colors.action, paddingHorizontal: 32, paddingVertical: 10 },
  actionText: { fontFamily: bold, color: colors.onAction, fontSize: 15, textAlign: 'center' },
});

