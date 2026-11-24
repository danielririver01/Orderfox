import { useFonts } from 'expo-font';
import { useRouter } from 'expo-router';
import { useState } from 'react';
import type { ReactNode } from 'react';
import { Alert, Image, Linking, Modal, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import type { ImageSourcePropType } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { AddressSheet } from '../components/address-sheet';
import { CustomerGate, useCustomerSession } from '../components/customer-session';
import { bold, BottomNavigation, colors } from '../components/discovery-ui';
import { HomeHeader } from '../components/home-header';

const icon = {
  avatar: require('../assets/profile-avatar.png'),
  orders: require('../assets/profile-orders.png'),
  address: require('../assets/profile-address.png'),
  payment: require('../assets/profile-payment.png'),
  bell: require('../assets/profile-bell.png'),
  heart: require('../assets/profile-heart.png'),
  help: require('../assets/profile-help.png'),
  settings: require('../assets/profile-settings.png'),
  rider: require('../assets/profile-rider.png'),
  hub: require('../assets/profile-hub.png'),
  web: require('../assets/profile-web.png'),
  stores: require('../assets/profile-stores.png'),
  logout: require('../assets/profile-logout.png'),
};

function Row({ title, subtitle, image, onPress, status, trailing }: {
  title: string;
  subtitle?: string;
  image: ImageSourcePropType;
  onPress?: () => void;
  status?: string;
  trailing?: ReactNode;
}) {
  const content = <>
    <Image accessible={false} source={image} style={styles.icon} />
    <View style={styles.grow}>
      <Text style={styles.rowTitle}>{title}</Text>
      {subtitle && <Text style={styles.caption}>{subtitle}</Text>}
      {status && <Text style={styles.status}>{status}</Text>}
    </View>
    {trailing}
    {onPress && subtitle && <Text accessible={false} style={styles.chevron}>›</Text>}
  </>;
  return onPress
    ? <Pressable accessibilityRole="button" onPress={onPress} style={styles.row}>{content}</Pressable>
    : <View style={styles.row}>{content}</View>;
}

function Group({ children }: { children: ReactNode }) {
  return <View style={styles.card}>{children}</View>;
}

function Divider() {
  return <View style={styles.divider} />;
}

export default function ProfileScreen() {
  const router = useRouter();
  const session = useCustomerSession();
  const { account } = session;
  const [panel, setPanel] = useState<'addresses' | 'edit' | 'login' | null>(null);
  const [name, setName] = useState({ first: '', last: '' });
  const [saving, setSaving] = useState(false);
  const [leaving, setLeaving] = useState(false);
  useFonts({
    'Plus Jakarta Sans': require('../assets/PlusJakartaSans-Regular.ttf'),
    'Plus Jakarta Sans Bold': require('../assets/PlusJakartaSans-Bold.ttf'),
  });

  const displayName = [account?.firstName, account?.lastName].filter(Boolean).join(' ');
  const initials = [account?.firstName, account?.lastName]
    .flatMap(part => Array.from(part?.trim() ?? '').slice(0, 1)).join('').toLocaleUpperCase('es-CO');

  async function saveName() {
    if (!account || saving || !name.first.trim()) return;
    setSaving(true);
    try {
      await account.updateName(name.first.trim(), name.last.trim());
      setPanel(null);
    } catch {
      Alert.alert('No pudimos guardar tu nombre', 'Revisa tu conexión e inténtalo de nuevo.');
    } finally {
      setSaving(false);
    }
  }

  async function leave() {
    if (!session.signOut || leaving) return;
    setLeaving(true);
    try {
      await session.signOut();
      router.dismissTo('/');
    } catch {
      Alert.alert('No pudimos cerrar la sesión', 'Inténtalo de nuevo.');
    } finally {
      setLeaving(false);
    }
  }

  function edit() {
    if (!account) {
      setPanel('login');
      return;
    }
    setName({ first: account.firstName, last: account.lastName });
    setPanel('edit');
  }

  return <SafeAreaView edges={['top', 'left', 'right']} style={styles.screen}>
    <HomeHeader />
    <ScrollView contentContainerStyle={styles.column}>
      <View style={styles.titleBlock}>
        <Text accessibilityRole="header" style={styles.title}>Perfil</Text>
        <Text style={styles.subtitle}>Gestiona tu cuenta y tus preferencias.</Text>
      </View>

      <Group>
        <Pressable accessibilityRole="button" accessibilityLabel={account ? 'Editar perfil' : 'Iniciar sesión'}
          onPress={edit} disabled={session.status === 'loading'} style={[styles.row, styles.identity]}>
          {initials
            ? <View style={styles.initials}><Text style={styles.initialsText}>{initials}</Text></View>
            : <Image accessible={false} source={icon.avatar} style={styles.initials} />}
          <View style={styles.identityDivider} />
          <View style={styles.grow}>
            <Text style={styles.accountName}>{displayName || (account ? 'Tu cuenta' : session.status === 'loading' ? 'Cargando tu cuenta…' : 'Tu perfil')}</Text>
            {account?.email && <Text style={styles.caption}>{account.email}</Text>}
            <Text style={styles.edit}>{account ? 'Editar perfil' : 'Iniciar sesión'}</Text>
          </View>
          <Text accessible={false} style={styles.chevron}>›</Text>
        </Pressable>
      </Group>

      <Group><Row image={icon.orders} title="Mis pedidos" subtitle="Consulta el estado de tus pedidos"
        onPress={() => router.push('/pedidos')} /></Group>

      <Group>
        <Row image={icon.address} title="Mis direcciones" subtitle="Administra tus direcciones de entrega"
          onPress={() => setPanel('addresses')} />
        <Divider />
        <Row image={icon.payment} title="Métodos de pago" subtitle="Gestiona tus tarjetas y pagos" status="Próximamente" />
        <Divider />
        <Row image={icon.bell} title="Notificaciones" subtitle="Elige qué comunicaciones recibir" status="Próximamente" />
        <Divider />
        <Row image={icon.heart} title="Favoritos" subtitle="Tus productos y comercios preferidos" status="Próximamente" />
        <Divider />
        <Row image={icon.help} title="Ayuda y soporte" subtitle="Resuelve dudas y recibe asistencia"
          onPress={() => router.push('/pedidos')} />
        <Divider />
        <Row image={icon.settings} title="Configuración" subtitle="Preferencias de la app y privacidad" status="Próximamente" />
      </Group>

      <Group>
        <View style={styles.appsHeading}>
          <Text accessibilityRole="header" style={styles.sectionTitle}>Aplicaciones oficiales</Text>
          <Text style={styles.caption}>Descarga las apps oficiales de Velzia GO y evita aplicaciones falsas.</Text>
        </View>
        <Divider />
        <Row image={icon.rider} title="Velzia Rider" subtitle="Para repartidores" status="Próximamente"
          trailing={<Image accessible={false} source={icon.stores} style={styles.storeMarks} />} />
        <Divider />
        <Row image={icon.hub} title="Velzia Hub" subtitle="Para comercios" status="Próximamente"
          trailing={<Image accessible={false} source={icon.stores} style={styles.storeMarks} />} />
        <Divider />
        <Row image={icon.web} title="Sitio web oficial" subtitle="velzia.shop"
          onPress={() => { void Linking.openURL('https://velzia.shop').catch(() => {
            Alert.alert('No pudimos abrir el sitio web');
          }); }} />
      </Group>

      {session.signOut && <Group><Row image={icon.logout}
        title={leaving ? 'Cerrando sesión…' : 'Cerrar sesión'} onPress={leaving ? undefined : leave} /></Group>}
    </ScrollView>
    <BottomNavigation />

    <AddressSheet visible={panel === 'addresses'} onClose={() => setPanel(null)} />
    <Modal visible={panel === 'edit' || panel === 'login'} animationType="slide"
      onRequestClose={() => { if (!saving) setPanel(null); }}>
      <SafeAreaView style={styles.screen}>
        <Pressable accessibilityRole="button" disabled={saving} style={styles.modalAction}
          onPress={() => setPanel(null)}><Text style={styles.edit}>Volver a Perfil</Text></Pressable>
        {panel === 'login' && session.status !== 'ready' && <CustomerGate title="Iniciar sesión"><View /></CustomerGate>}
        {panel === 'login' && session.status === 'ready' && <Pressable style={styles.modalAction}
          onPress={() => setPanel(null)}><Text style={styles.rowTitle}>Ver mi perfil</Text></Pressable>}
        {panel === 'edit' && <View style={styles.form}>
          <Text accessibilityRole="header" style={styles.sectionTitle}>Editar perfil</Text>
          <Text style={styles.caption}>Nombre</Text>
          <TextInput accessibilityLabel="Nombre" autoComplete="given-name" editable={!saving} maxLength={80}
            value={name.first} onChangeText={first => setName(current => ({ ...current, first }))} style={styles.input} />
          <Text style={styles.caption}>Apellidos</Text>
          <TextInput accessibilityLabel="Apellidos" autoComplete="family-name" editable={!saving} maxLength={80}
            value={name.last} onChangeText={last => setName(current => ({ ...current, last }))} style={styles.input} />
          <Pressable accessibilityRole="button" disabled={saving || !name.first.trim()} style={styles.modalAction}
            onPress={saveName}><Text style={styles.edit}>{saving ? 'Guardando…' : 'Guardar cambios'}</Text></Pressable>
        </View>}
      </SafeAreaView>
    </Modal>
  </SafeAreaView>;
}

const ink = colors.ink;
const accent = colors.link;
const regular = 'Plus Jakarta Sans';

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.canvas },
  column: { width: '100%', maxWidth: 460, alignSelf: 'center', paddingHorizontal: 16, paddingTop: 4, paddingBottom: 18, gap: 9 },
  titleBlock: { paddingHorizontal: 7, paddingBottom: 2 },
  title: { fontFamily: bold, fontSize: 26, color: ink },
  subtitle: { fontFamily: regular, fontSize: 12, color: ink },
  card: { paddingHorizontal: 12, borderRadius: 12, backgroundColor: colors.surface, borderColor: colors.border,
    borderWidth: StyleSheet.hairlineWidth, shadowColor: colors.shadow, shadowOpacity: 0.08,
    shadowOffset: { width: 0, height: 2 }, shadowRadius: 4, elevation: 1 },
  grow: { flex: 1 },
  row: { flexDirection: 'row', alignItems: 'center', minHeight: 44, paddingVertical: 4, gap: 11 },
  rowTitle: { fontFamily: bold, fontSize: 13, color: ink },
  caption: { fontFamily: regular, fontSize: 11, color: ink },
  status: { fontFamily: regular, fontSize: 10, color: colors.muted },
  icon: { width: 32, height: 31, resizeMode: 'contain' },
  chevron: { color: ink, fontSize: 23, lineHeight: 26 },
  divider: { borderTopWidth: StyleSheet.hairlineWidth, borderColor: colors.border },
  identity: { minHeight: 72, paddingVertical: 10 },
  identityDivider: { height: 36, borderLeftWidth: StyleSheet.hairlineWidth, borderColor: colors.border },
  initials: { height: 49, width: 49, borderRadius: 25, backgroundColor: colors.neutral,
    alignItems: 'center', justifyContent: 'center' },
  initialsText: { fontFamily: bold, fontSize: 21, color: accent },
  accountName: { fontFamily: bold, fontSize: 16, color: ink },
  edit: { fontFamily: bold, fontSize: 12, color: accent, marginTop: 4 },
  appsHeading: { paddingTop: 7, paddingBottom: 7 },
  sectionTitle: { fontFamily: bold, fontSize: 15, color: ink },
  storeMarks: { width: 48, height: 16, resizeMode: 'contain' },
  form: { padding: 16, gap: 8 },
  modalAction: { minHeight: 44, justifyContent: 'center', paddingHorizontal: 16 },
  input: { minHeight: 44, backgroundColor: colors.surface, borderRadius: 10, paddingHorizontal: 12, color: ink },
});
