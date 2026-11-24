import { ApiError, marketplaceOrdersApi, marketplaceSupportApi } from '@velzia/api-client';
import type { MarketplaceOrder, MarketplaceSupportRequest } from '@velzia/api-client';
import { useLocalSearchParams } from 'expo-router';
import { useEffect, useRef, useState } from 'react';
import { Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import { colors } from '../../components/discovery-ui';
import { OrderScreen, orderStyles } from '../../components/order-ui';
import { CustomerGate } from '../../components/customer-session';

const deliveredReasons = [
  'Faltó un producto o adición',
  'Producto o empaque averiado',
  'Cobro incorrecto',
  'Inconveniente con la entrega',
];
const cancelledReasons = ['Cancelación o devolución', 'Cobro incorrecto', 'Otro problema con el pedido'];

const styles = StyleSheet.create({
  section: { gap: 12 },
  option: { minHeight: 48, backgroundColor: colors.neutral, borderRadius: 13,
    paddingHorizontal: 14, justifyContent: 'center', borderWidth: 1, borderColor: 'transparent' },
  selectedOption: { borderColor: colors.accent },
  optionText: { color: colors.ink, fontFamily: 'Plus Jakarta Sans', fontSize: 14 },
  input: { backgroundColor: colors.canvas, color: colors.ink, borderRadius: 12,
    minHeight: 110, padding: 14, textAlignVertical: 'top', fontFamily: 'Plus Jakarta Sans', fontSize: 14 },
  error: { color: colors.error, fontFamily: 'Plus Jakarta Sans', fontSize: 13 },
  caseTitle: { color: colors.success },
});

type PendingSubmission = { key: string; reason: string; description: string };

function newSubmissionKey() {
  return `case_${Date.now().toString(36)}_${Math.random().toString(36).slice(2)}_${Math.random().toString(36).slice(2)}`;
}

export default function HelpScreen() {
  return <CustomerGate title="Ayuda y soporte" back><OrderHelp /></CustomerGate>;
}

function OrderHelp() {
  const { orderId } = useLocalSearchParams<{ orderId: string }>();
  const id = Number(orderId);
  const [order, setOrder] = useState<MarketplaceOrder | null>(null);
  const [cases, setCases] = useState<MarketplaceSupportRequest[]>([]);
  const [state, setState] = useState<'loading' | 'ready' | 'login' | 'missing' | 'error'>('loading');
  const [reason, setReason] = useState('');
  const [description, setDescription] = useState('');
  const [saved, setSaved] = useState<MarketplaceSupportRequest | null>(null);
  const [error, setError] = useState('');
  const [sending, setSending] = useState(false);
  const sendingRef = useRef(false);
  const pending = useRef<PendingSubmission | null>(null);

  useEffect(() => {
    if (!Number.isSafeInteger(id) || id < 1) {
      setState('missing');
      return;
    }
    let active = true;
    Promise.all([marketplaceOrdersApi.get(id), marketplaceSupportApi.list(id)]).then(
      ([foundOrder, foundCases]) => {
        if (!active) return;
        setOrder(foundOrder);
        setCases(foundCases);
        setState('ready');
      },
      failure => {
        if (!active) return;
        setState(failure instanceof ApiError && failure.status === 401 ? 'login'
          : failure instanceof ApiError && failure.status === 404 ? 'missing' : 'error');
      },
    );
    return () => { active = false; };
  }, [id]);

  function selectReason(value: string) {
    if (value === reason) return;
    setReason(value);
    setSaved(null);
    setError('');
    pending.current = null;
  }

  function changeDescription(value: string) {
    setDescription(value);
    setSaved(null);
    setError('');
    pending.current = null;
  }

  async function sendCase() {
    if (sendingRef.current || !order) return;
    const text = description.trim();
    if (!reason || !text) {
      setError('Selecciona un motivo y cuenta qué sucedió.');
      return;
    }
    if (pending.current?.reason !== reason || pending.current.description !== text) {
      pending.current = { key: newSubmissionKey(), reason, description: text };
    }

    sendingRef.current = true;
    setSending(true);
    setError('');
    try {
      const result = await marketplaceSupportApi.create(order.id, pending.current.key, {
        reason, description: text,
      });
      setCases(current => [result, ...current.filter(item => item.id !== result.id)]);
      setSaved(result);
      setDescription('');
      setReason('');
      pending.current = null;
    } catch (failure) {
      if (failure instanceof ApiError && failure.status === 409) pending.current = null;
      setError(failure instanceof ApiError && failure.status === 401
        ? 'Tu sesión terminó. Inicia sesión y vuelve a intentarlo.'
        : 'No pudimos registrar el caso. Reintenta para comprobar si se recibió.');
    } finally {
      sendingRef.current = false;
      setSending(false);
    }
  }

  const reasons = order?.status === 'cancelled' ? cancelledReasons : deliveredReasons;

  return <OrderScreen title="Ayuda y soporte" back>
    {state === 'loading' ? <Text style={orderStyles.notice}>Cargando pedido…</Text> : null}
    {state === 'login' ? <Text style={orderStyles.notice}>Inicia sesión para consultar la ayuda de tu pedido.</Text> : null}
    {state === 'missing' ? <Text style={orderStyles.notice}>No encontramos este pedido en tu cuenta.</Text> : null}
    {state === 'error' ? <Text style={orderStyles.notice}>No pudimos cargar el pedido. Revisa tu conexión e inténtalo de nuevo.</Text> : null}
    {order ? <>
      <View style={orderStyles.card}>
        <Text style={orderStyles.cardTitle}>{order.store_name}</Text>
        <Text style={orderStyles.muted}>Pedido #{order.order_number}</Text>
      </View>
      {saved ? <View accessibilityLiveRegion="polite" style={orderStyles.card}>
        <Text style={[orderStyles.cardTitle, styles.caseTitle]}>Caso registrado · Radicado #{saved.id}</Text>
        <Text style={orderStyles.muted}>Puedes consultar este radicado aquí cuando vuelvas a abrir el pedido.</Text>
      </View> : null}
      {['delivered', 'cancelled'].includes(order.status) ? <View style={styles.section}>
        <Text accessibilityRole="header" style={orderStyles.sectionTitle}>¿Qué ocurrió con tu pedido?</Text>
        <View style={orderStyles.card}>
          {reasons.map(option => <Pressable
            key={option}
            accessibilityRole="button"
            accessibilityState={{ selected: reason === option }}
            disabled={sending}
            onPress={() => selectReason(option)}
            style={[styles.option, reason === option && styles.selectedOption]}
          >
            <Text style={styles.optionText}>{option}</Text>
          </Pressable>)}
          <TextInput
            accessibilityLabel="Cuéntanos qué sucedió con el pedido"
            multiline
            editable={!sending}
            maxLength={2000}
            value={description}
            onChangeText={changeDescription}
            placeholder="Cuéntanos brevemente qué sucedió…"
            placeholderTextColor={colors.muted}
            style={styles.input}
          />
          {error ? <Text accessibilityLiveRegion="polite" style={styles.error}>{error}</Text> : null}
          <Pressable accessibilityRole="button" disabled={sending} onPress={sendCase} style={orderStyles.action}>
            <Text style={orderStyles.actionText}>{sending ? 'Registrando…' : 'Registrar caso'}</Text>
          </Pressable>
        </View>
      </View> : <Text style={orderStyles.notice}>Este pedido sigue en curso. El registro de reclamos sobre la entrega estará disponible cuando finalice.</Text>}
      {cases.length > 0 ? <View style={styles.section}>
        <Text accessibilityRole="header" style={orderStyles.sectionTitle}>Casos de este pedido</Text>
        {cases.map(item => <View key={item.id} style={orderStyles.card}>
          <Text style={orderStyles.cardTitle}>Radicado #{item.id}</Text>
          <Text style={orderStyles.body}>{item.reason}</Text>
          <Text style={orderStyles.muted}>Estado: {item.status === 'open' ? 'Abierto' : item.status}</Text>
        </View>)}
      </View> : null}
    </> : null}
  </OrderScreen>;
}
