import { useSignIn, useSignUp } from '@clerk/expo';
import { useEffect, useRef, useState } from 'react';
import { View } from 'react-native';
import { HubButton, HubField, HubNotice } from './hub-ui';

/** Correo/código con el SDK instalado: un solo acceso para cuentas nuevas y existentes. */
export function MerchantSignIn() {
  const { signIn, fetchStatus: signInStatus } = useSignIn();
  const { signUp, fetchStatus: signUpStatus } = useSignUp();
  const mode = useRef<'signIn' | 'signUp'>('signIn');
  const locked = useRef(false);
  const [email, setEmail] = useState(''), [code, setCode] = useState('');
  const [step, setStep] = useState<'email' | 'code' | 'mfa' | 'finish'>('email');
  const [busy, setBusy] = useState(false), [error, setError] = useState('');
  const [retryAt, setRetryAt] = useState(0), [remaining, setRemaining] = useState(0);
  const fetching = busy || signInStatus === 'fetching' || signUpStatus === 'fetching';
  useEffect(() => {
    if (!retryAt) return;
    const tick = () => setRemaining(Math.max(0, Math.ceil((retryAt - Date.now()) / 1000)));
    tick(); const timer = setInterval(tick, 1000); return () => clearInterval(timer);
  }, [retryAt]);
  function cooldown() { setRemaining(30); setRetryAt(Date.now() + 30_000); }
  async function run(action: () => Promise<void>) {
    if (locked.current || fetching) return;
    locked.current = true; setBusy(true); setError('');
    try { await action(); }
    catch { setError('No pudimos completar este paso. Comprueba el correo o el código e inténtalo de nuevo.'); }
    finally { locked.current = false; setBusy(false); }
  }
  async function send() {
    if (step === 'email') {
      const result = await signIn.create({ identifier: email.trim() });
      if (result.error) {
        const detail = result.error as { errors?: { code?: string }[] };
        if (!detail.errors?.some(item => item.code === 'form_identifier_not_found')) throw result.error;
        const created = await signUp.create({ emailAddress: email.trim() });
        if (created.error) throw created.error;
        mode.current = 'signUp';
      } else mode.current = 'signIn';
    }
    const result = mode.current === 'signUp' ? await signUp.verifications.sendEmailCode()
      : step === 'mfa' ? await signIn.mfa.sendEmailCode() : await signIn.emailCode.sendCode();
    if (result.error) throw result.error;
    if (step === 'email') setStep('code');
    setCode(''); cooldown();
  }
  async function finish() {
    setStep('finish');
    const result = mode.current === 'signUp' ? await signUp.finalize() : await signIn.finalize();
    if (result.error) throw result.error;
  }
  async function verify() {
    const result = mode.current === 'signUp' ? await signUp.verifications.verifyEmailCode({ code })
      : step === 'mfa' ? await signIn.mfa.verifyEmailCode({ code }) : await signIn.emailCode.verifyCode({ code });
    if (result.error) throw result.error;
    if ((mode.current === 'signUp' ? signUp.status : signIn.status) === 'complete') { await finish(); return; }
    if (mode.current === 'signIn' && step === 'code' &&
      (signIn.status === 'needs_second_factor' || signIn.status === 'needs_client_trust') &&
      signIn.supportedSecondFactors?.some(factor => factor.strategy === 'email_code')) {
      setStep('mfa'); setCode(''); const next = await signIn.mfa.sendEmailCode();
      if (next.error) throw next.error; cooldown(); return;
    }
    setError('Tu cuenta requiere un paso adicional. Contacta con soporte para continuar.');
  }
  return <View>
    {step === 'email' ? <HubField label="Correo de tu cuenta" value={email} onChangeText={setEmail} keyboardType="email-address" autoCapitalize="none" autoComplete="email" maxLength={120} editable={!fetching} />
      : step !== 'finish' && <><HubNotice>Enviamos un código a {email.trim()}{step === 'mfa' ? ' para verificar este dispositivo.' : '.'}</HubNotice><HubField label="Código de acceso" value={code} onChangeText={value => setCode(value.replace(/\D/g, '').slice(0, 6))} keyboardType="number-pad" autoComplete="one-time-code" maxLength={6} editable={!fetching} /></>}
    <View nativeID="clerk-captcha" />
    {!!error && <HubNotice error>{error}</HubNotice>}
    <HubButton busy={fetching} disabled={step === 'email' ? !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim()) : step !== 'finish' && code.length !== 6}
      onPress={() => void run(step === 'email' ? send : step === 'finish' ? finish : verify)}>{step === 'email' ? 'Enviar código de acceso' : step === 'finish' ? 'Activar mi sesión' : 'Verificar código de acceso'}</HubButton>
    {(step === 'code' || step === 'mfa') && <HubButton secondary disabled={fetching || remaining > 0} onPress={() => void run(send)}>{remaining > 0 ? `Reenviar en ${remaining} s` : 'Reenviar código de acceso'}</HubButton>}
    {step !== 'email' && <HubButton secondary disabled={fetching} onPress={() => { signIn.reset(); signUp.reset(); setStep('email'); setCode(''); setError(''); setRetryAt(0); setRemaining(0); }}>Cambiar correo</HubButton>}
  </View>;
}
