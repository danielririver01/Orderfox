import type { ReactNode } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import type { TextInputProps } from 'react-native';
import { operationsColors as c, operationsType as t } from '@velzia/ui/src/operations-theme';

export function HubTitle({ step, eyebrow, title, children }: { step?: number; eyebrow: string; title: string; children?: ReactNode }) {
  return <View style={s.intro}>{step && <View style={s.progress}>
    {[1, 2, 3].map(value => <View key={value} style={[s.track, value <= step && s.trackActive]} />)}
    <Text style={s.step}>PASO 0{step} / 03</Text>
  </View>}<Text style={s.eyebrow}>{eyebrow}</Text><Text accessibilityRole="header" style={s.title}>{title}</Text>{children && <Text style={s.body}>{children}</Text>}</View>;
}
export function HubButton({ children, onPress, disabled, secondary = false, busy = false }: {
  children: ReactNode; onPress: () => void; disabled?: boolean; secondary?: boolean; busy?: boolean;
}) {
  return <Pressable accessibilityRole="button" accessibilityState={{ disabled: !!disabled || busy, busy }} disabled={disabled || busy}
    onPress={onPress} style={({ pressed }) => [s.button, secondary && s.secondary, (disabled || busy) && s.disabled, pressed && s.pressed]}>
    {busy && <ActivityIndicator size="small" color={c.graphite} />}<Text style={[s.buttonText, secondary && s.secondaryText]}>{children}</Text>
  </Pressable>;
}
export function HubField({ label, ...props }: TextInputProps & { label: string }) {
  return <View style={s.field}><Text style={s.label}>{label}</Text><TextInput accessibilityLabel={label} placeholderTextColor={c.muted} {...props} style={[s.input, props.style]} /></View>;
}
export function HubNotice({ children, error = false }: { children: ReactNode; error?: boolean }) {
  return <Text accessibilityRole={error ? 'alert' : undefined} accessibilityLiveRegion="polite" style={[s.notice, error && s.error]}>{children}</Text>;
}
export function HubCheck({ label, checked, onPress, disabled }: { label: string; checked: boolean; onPress: () => void; disabled?: boolean }) {
  return <Pressable accessibilityRole="checkbox" accessibilityLabel={label} accessibilityState={{ checked, disabled }} disabled={disabled} onPress={onPress} style={s.check}>
    <Text style={[s.checkbox, checked && s.checked]}>{checked ? '✓' : ''}</Text><Text style={s.checkLabel}>{label}</Text>
  </Pressable>;
}
export const s = StyleSheet.create({
  content: { paddingHorizontal: 24, paddingBottom: 24 }, intro: { marginBottom: 22 },
  progress: { flexDirection: 'row', gap: 5, alignItems: 'center', marginBottom: 28 }, track: { width: 30, height: 4, borderRadius: 3, backgroundColor: c.line }, trackActive: { backgroundColor: '#739729' }, step: { marginLeft: 'auto', fontFamily: t.regular, fontSize: 10, color: c.muted },
  eyebrow: { color: c.green, fontFamily: t.bold, fontSize: 10, letterSpacing: 1 }, title: { fontFamily: t.bold, color: c.graphite, fontSize: 32, lineHeight: 39, letterSpacing: -1.5, marginTop: 13, marginBottom: 14 },
  body: { color: c.muted, fontFamily: t.regular, fontSize: 13, lineHeight: 23 },
  button: { backgroundColor: c.lime, minHeight: 54, padding: 16, borderRadius: 12, alignItems: 'center', justifyContent: 'center', flexDirection: 'row', gap: 10, marginTop: 16 },
  buttonText: { fontFamily: t.bold, color: c.graphite, fontSize: 13, lineHeight: 21, textAlign: 'center' }, secondary: { backgroundColor: c.white, borderWidth: 1, borderColor: c.line }, secondaryText: { color: c.graphite }, disabled: { opacity: .5 }, pressed: { opacity: .75 },
  field: { marginBottom: 18 }, label: { fontFamily: t.bold, color: c.graphite, fontSize: 12, lineHeight: 20, marginBottom: 8 },
  input: { backgroundColor: c.mist, borderWidth: 1, borderColor: c.line, borderRadius: 10, padding: 14, minHeight: 48, fontFamily: t.regular, color: c.graphite, fontSize: 16 },
  notice: { fontFamily: t.regular, fontSize: 12, lineHeight: 22, color: c.green, backgroundColor: '#eef3e6', padding: 14, borderRadius: 10, marginVertical: 12 }, error: { color: '#923530', backgroundColor: '#fff0ee' },
  check: { flexDirection: 'row', alignItems: 'center', gap: 11, minHeight: 48, paddingVertical: 10 }, checkbox: { width: 23, height: 23, borderRadius: 6, borderWidth: 1, borderColor: '#89919a', textAlign: 'center', fontSize: 16, color: c.graphite, overflow: 'hidden' }, checked: { backgroundColor: c.lime, borderColor: '#739729' }, checkLabel: { fontFamily: t.regular, fontSize: 12, lineHeight: 21, flex: 1, color: c.graphite },
  back: { paddingVertical: 14, minHeight: 44 }, backText: { fontFamily: t.regular, fontSize: 12, color: c.muted }, row: { flexDirection: 'row', gap: 12 }, flex: { flex: 1 },
});
