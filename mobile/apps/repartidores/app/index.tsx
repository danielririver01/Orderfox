import { OperationsShell } from '@velzia/ui/src/operations-shell';
import { RiderWaiting } from '@velzia/ui/src/rider-offer';

export default function HomeScreen() {
  return (
    <OperationsShell product="rider"><RiderWaiting /></OperationsShell>
  );
}
