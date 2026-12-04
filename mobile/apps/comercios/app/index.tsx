import { HubWelcome } from '@velzia/ui/src/hub-welcome';
import { OperationsShell } from '@velzia/ui/src/operations-shell';
import { useState } from 'react';
import { HubOnboarding } from '../components/hub-onboarding';
import { MerchantGate } from '../components/merchant-session';

export default function HomeScreen() {
  const [started, setStarted] = useState(false);
  return (
    <OperationsShell product="hub">{!started
      ? <HubWelcome onActivate={() => setStarted(true)} />
      : <MerchantGate><HubOnboarding onExit={() => setStarted(false)} /></MerchantGate>}</OperationsShell>
  );
}
