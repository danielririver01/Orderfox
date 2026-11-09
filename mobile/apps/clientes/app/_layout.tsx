import { Stack } from 'expo-router';
import { configureApiAccessToken } from '@velzia/api-client';
import { readAccessToken } from '@velzia/auth';

configureApiAccessToken(readAccessToken);

export default function RootLayout() {
  return <Stack screenOptions={{ headerShown: false }} />;
}
