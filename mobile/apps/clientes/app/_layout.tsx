import { Stack } from 'expo-router';
import { CustomerSessionProvider } from '../components/customer-session';

export default function RootLayout() {
  return <CustomerSessionProvider><Stack screenOptions={{ headerShown: false }} /></CustomerSessionProvider>;
}
