import { SignIn } from '@clerk/expo/web';
import { usePathname } from 'expo-router';

export function CustomerSignIn() {
  const pathname = usePathname();
  return <SignIn routing="hash" forceRedirectUrl={pathname} signUpForceRedirectUrl={pathname} />;
}
