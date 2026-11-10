import { useHostedAuth } from '@clerk/expo/hosted-auth';
import { useState } from 'react';
import { Pressable, Text } from 'react-native';
import { orderStyles } from './order-ui';

export function CustomerSignIn() {
  const { startHostedAuth } = useHostedAuth();
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  async function signIn() {
    setBusy(true);
    setFailed(false);
    try {
      await startHostedAuth();
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  return <>
    <Pressable accessibilityRole="button" disabled={busy} onPress={signIn} style={orderStyles.action}>
      <Text style={orderStyles.actionText}>{busy ? 'Abriendo…' : 'Iniciar sesión'}</Text>
    </Pressable>
    {failed ? <Text accessibilityLiveRegion="polite" style={orderStyles.notice}>
      No pudimos abrir el inicio de sesión. Intenta de nuevo.
    </Text> : null}
  </>;
}
