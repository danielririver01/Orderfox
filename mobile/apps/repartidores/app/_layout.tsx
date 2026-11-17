import { Stack } from 'expo-router';
import { configureApiAccessToken } from '@velzia/api-client';
import { readAccessToken } from '@velzia/auth';
import { AppVersionGate } from '@velzia/ui';

configureApiAccessToken(readAccessToken);

export default function RootLayout() {
  return <AppVersionGate app="repartidores">
    <Stack screenOptions={{ headerShown: false }} />
  </AppVersionGate>;
}
