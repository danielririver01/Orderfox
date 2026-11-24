import { Stack } from 'expo-router';
import { AppVersionGate } from '@velzia/ui';
import { StartupSplash } from '../components/startup-splash';
import { CustomerSessionProvider } from '../components/customer-session';
import { CartProvider } from '../lib/cart';
import { DeliveryAddressProvider } from '../lib/delivery-address';
import { colors } from '../lib/colors';

export default function RootLayout() {
  return <AppVersionGate app="clientes" appearance={colors}><StartupSplash><CustomerSessionProvider><DeliveryAddressProvider><CartProvider>
    <Stack screenOptions={{ headerShown: false }} />
  </CartProvider></DeliveryAddressProvider></CustomerSessionProvider></StartupSplash></AppVersionGate>;
}
