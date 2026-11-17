import type { Href } from 'expo-router';
import { Link, usePathname } from 'expo-router';
import { Image, Pressable, StyleSheet, View } from 'react-native';

const avatar = require('../assets/profile-avatar.png');

export function ProfileAvatar() {
  const pathname = usePathname();
  const icon = <Image accessible={false} source={avatar} style={styles.image} />;
  if (pathname === '/perfil') return <View style={styles.target}>{icon}</View>;
  return <Link href={'/perfil' as Href} asChild>
    <Pressable accessibilityRole="link" accessibilityLabel="Abrir perfil" style={styles.target}>
      {icon}
    </Pressable>
  </Link>;
}

const styles = StyleSheet.create({
  target: { width: 44, height: 44, alignItems: 'center', justifyContent: 'center' },
  image: { width: 34, height: 34, borderRadius: 17 },
});
