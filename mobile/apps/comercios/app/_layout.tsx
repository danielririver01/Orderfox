import { Stack } from 'expo-router';
import { AppVersionGate } from '@velzia/ui';
import { operationsAppearance, operationsColors } from '@velzia/ui/src/operations-theme';
import { MerchantSessionProvider } from '../components/merchant-session';

export default function RootLayout() {
  return <AppVersionGate app="comercios" appearance={operationsAppearance()}>
    <MerchantSessionProvider><Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: operationsColors.white } }} /></MerchantSessionProvider>
  </AppVersionGate>;
}
