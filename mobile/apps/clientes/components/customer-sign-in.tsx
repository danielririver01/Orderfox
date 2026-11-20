import { useSignIn, useSignUp } from '@clerk/expo';
import { useEffect, useRef, useState } from 'react';
import { Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import { colors } from './discovery-ui';
import { orderStyles } from './order-ui';

const resendDelay = 30_000;
const codeLength = 6;

export function CustomerSignIn() {
  const { signIn, fetchStatus: signInFetchStatus } = useSignIn();
  const { signUp, fetchStatus: signUpFetchStatus } = useSignUp();
  const [register, setRegister] = useState(false);
  const [email, setEmail] = useState('');
  const [code, setCode] = useState('');
  const [codeFocused, setCodeFocused] = useState(false);
  const [step, setStep] = useState<'email' | 'code' | 'secondCode' | 'finish'>('email');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [resendAt, setResendAt] = useState(0);
  const [secondsLeft, setSecondsLeft] = useState(0);
  const pending = useRef(false);
  const submitting = busy || signInFetchStatus === 'fetching' || signUpFetchStatus === 'fetching';
  const address = email.trim();

  useEffect(() => {
    if (!resendAt) return;
    const update = () => {
      const seconds = Math.max(0, Math.ceil((resendAt - Date.now()) / 1000));
      setSecondsLeft(seconds);
      if (!seconds) setResendAt(0);
    };
    update();
    const timer = setInterval(update, 1000);
    return () => clearInterval(timer);
  }, [resendAt]);

  function startCooldown() {
    setSecondsLeft(resendDelay / 1000);
    setResendAt(Date.now() + resendDelay);
  }

  async function run(action: () => Promise<void>, failure: string) {
    if (pending.current || submitting) return;
    pending.current = true;
    setBusy(true);
    setMessage('');
    try {
      await action();
    } catch {
      setMessage(failure);
    } finally {
      pending.current = false;
      setBusy(false);
    }
  }

  async function sendCode() {
    if (step === 'email') {
      const { error } = register
        ? await signUp.create({ emailAddress: address })
        : await signIn.create({ identifier: address });
      if (error) throw error;
    }
    const { error } = register ? await signUp.verifications.sendEmailCode()
      : step === 'secondCode' ? await signIn.mfa.sendEmailCode()
      : await signIn.emailCode.sendCode();
    if (error) throw error;
    setCode('');
    if (step === 'email') setStep('code');
    else setMessage('Enviamos otro código a tu correo.');
    startCooldown();
  }

  async function finish() {
    setStep('finish');
    const { error } = await (register ? signUp.finalize() : signIn.finalize());
    if (error) setMessage('El código fue verificado. Intenta activar tu sesión de nuevo.');
  }

  async function verifyCode(code: string) {
    const { error } = register ? await signUp.verifications.verifyEmailCode({ code })
      : step === 'secondCode' ? await signIn.mfa.verifyEmailCode({ code })
      : await signIn.emailCode.verifyCode({ code });
    if (error) throw error;

    if ((register ? signUp.status : signIn.status) === 'complete') {
      await finish();
      return;
    }
    if (!register && step === 'code' &&
      (signIn.status === 'needs_second_factor' || signIn.status === 'needs_client_trust') &&
      signIn.supportedSecondFactors?.some(factor => factor.strategy === 'email_code')) {
      setStep('secondCode');
      setCode('');
      setSecondsLeft(0);
      setResendAt(0);
      const result = await signIn.mfa.sendEmailCode();
      if (result.error) {
        setMessage('No pudimos enviar el código adicional. Toca Reenviar código para intentarlo.');
        return;
      }
      startCooldown();
      return;
    }
    setMessage('Tu cuenta requiere un paso adicional. Contacta con Ayuda y soporte para continuar.');
  }

  function editEmail() {
    setCode('');
    setStep('email');
    setMessage('');
    setSecondsLeft(0);
    setResendAt(0);
  }

  function submit() {
    if (step === 'email') {
      return run(sendCode, register
        ? 'No pudimos iniciar el registro. Revisa el correo o intenta iniciar sesión si ya tienes cuenta.'
        : 'No pudimos enviar el código. Revisa el correo o crea una cuenta si eres nuevo.');
    }
    if (step === 'finish') return run(finish, 'No pudimos activar tu sesión. Intenta de nuevo.');
    return submitCode(code);
  }

  function submitCode(value: string) {
    if (value.length !== codeLength) return;
    return run(() => verifyCode(value), 'No pudimos verificar el código. Revisa los dígitos o solicita otro.');
  }

  function changeCode(value: string) {
    const digits = value.replace(/\D/g, '').slice(0, codeLength);
    setCode(digits);
    if (digits !== code) void submitCode(digits);
  }

  const enteringEmail = step === 'email';
  const enteringCode = step === 'code' || step === 'secondCode';
  return <View style={styles.form}>
    <Text accessibilityRole="header" style={orderStyles.sectionTitle}>
      {register ? 'Crea tu cuenta' : 'Inicia sesión'}
    </Text>
    {enteringEmail && <>
      <Text style={orderStyles.body}>Correo electrónico</Text>
      <TextInput key="email" accessibilityLabel="Correo electrónico" autoCapitalize="none"
        autoComplete="email" autoCorrect={false} editable={!submitting} inputMode="email"
        onChangeText={setEmail} style={styles.input} value={email} />
    </>}
    {enteringCode && <>
      <Text style={orderStyles.body}>
        {step === 'secondCode' ? 'Código adicional de' : 'Código de'} {codeLength} dígitos para {address}
      </Text>
      <View>
        <TextInput key={step} accessibilityLabel={`Código de verificación de ${codeLength} dígitos`}
          autoComplete="one-time-code" caretHidden editable={!submitting} inputMode="numeric"
          onFocus={() => setCodeFocused(true)} onBlur={() => setCodeFocused(false)}
          onChangeText={changeCode}
          style={StyleSheet.absoluteFill} value={code} />
        {/* The opaque row covers Android's native text while passing touches to the input. */}
        <View style={styles.codeRow} pointerEvents="none" accessible={false}
          importantForAccessibility="no-hide-descendants" accessibilityElementsHidden>
          {Array.from({ length: codeLength }, (_, index) => (
            <View key={index} style={[styles.codeCell, codeFocused && index === code.length && styles.codeCellActive]}>
              <Text style={styles.codeDigit}>{code[index] ?? ''}</Text>
            </View>
          ))}
        </View>
      </View>
    </>}
    <Pressable accessibilityRole="button" style={orderStyles.action} onPress={submit}
      disabled={submitting || (enteringEmail && !address) || (enteringCode && code.length !== codeLength)}>
      <Text style={orderStyles.actionText}>
        {submitting ? 'Un momento…' : enteringEmail ? 'Enviar código' : enteringCode ? 'Verificar código' : 'Continuar'}
      </Text>
    </Pressable>
    {enteringCode && <Pressable accessibilityRole="button" disabled={submitting || secondsLeft > 0}
      style={orderStyles.secondaryAction}
      onPress={() => run(sendCode, 'No pudimos reenviar el código. Intenta de nuevo en un momento.')}>
      <Text style={orderStyles.secondaryText}>
        {secondsLeft > 0 ? `Reenviar código en ${secondsLeft} s` : 'Reenviar código'}
      </Text>
    </Pressable>}
    <Pressable accessibilityRole="button" disabled={submitting} style={orderStyles.secondaryAction}
      onPress={() => {
        editEmail();
        if (enteringEmail) setRegister(!register);
      }}>
      <Text style={orderStyles.secondaryText}>
        {enteringEmail ? (register ? 'Ya tengo cuenta' : 'Crear cuenta') : 'Cambiar correo'}
      </Text>
    </Pressable>
    {message ? <Text accessibilityLiveRegion="polite" style={orderStyles.notice}>{message}</Text> : null}
  </View>;
}

const styles = StyleSheet.create({
  form: { gap: 12 },
  input: {
    minHeight: 48,
    paddingHorizontal: 14,
    borderWidth: 1,
    borderColor: colors.muted,
    borderRadius: 12,
    color: colors.ink,
    fontSize: 16,
  },
  codeRow: { flexDirection: 'row', gap: 8, backgroundColor: colors.canvas },
  codeCell: {
    flex: 1,
    minHeight: 52,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.muted,
    borderRadius: 10,
  },
  codeCellActive: { borderColor: colors.accent, borderWidth: 2 },
  codeDigit: { color: colors.ink, fontSize: 22 },
});
