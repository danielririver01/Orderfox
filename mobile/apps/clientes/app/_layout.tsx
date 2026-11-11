import { Stack } from 'expo-router';
import { CustomerSessionProvider } from '../components/customer-session';
import { CartProvider } from '../lib/cart';

export default function RootLayout() {
  return <CustomerSessionProvider><CartProvider>
    <Stack screenOptions={{ headerShown: false }} />
  </CartProvider></CustomerSessionProvider>;
}
