import { Stack } from 'expo-router';
import { configureApiAccessToken } from '@velzia/api-client';
import { readAccessToken } from '@velzia/auth';
import { AppVersionGate } from '@velzia/ui';
import { operationsAppearance, operationsColors } from '@velzia/ui/src/operations-theme';

configureApiAccessToken(readAccessToken);

export default function RootLayout() {
  return <AppVersionGate app="repartidores" appearance={operationsAppearance(true)}>
    <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: operationsColors.graphite } }} />
  </AppVersionGate>;
}
