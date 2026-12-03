import { useEffect, useRef, useState } from 'react';
import { KeyboardAvoidingView, Platform, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import * as Location from 'expo-location';
import { ApiError } from '@velzia/api-client';
import type { MarketplaceDeliveryAddress } from '@velzia/api-client';
import { useDeliveryAddress } from '../lib/delivery-address';
import { colors } from '../lib/colors';
import DeliveryMap from './delivery-map';
import type { DeliveryPoint } from './delivery-map';

const regular = 'Plus Jakarta Sans';
const bold = 'Plus Jakarta Sans Bold';

export function AddressEditor({ initial, onSaved, onCancel }: {
  initial?: MarketplaceDeliveryAddress; onSaved: () => void; onCancel: () => void;
}) {
  const { save } = useDeliveryAddress();
  const [label, setLabel] = useState(initial?.label ?? '');
  const [address, setAddress] = useState(initial?.address ?? '');
  const [instructions, setInstructions] = useState(initial?.instructions ?? '');
  const [lat, setLat] = useState(initial?.lat == null ? '' : String(initial.lat));
  const [lng, setLng] = useState(initial?.lng == null ? '' : String(initial.lng));
  const [coordinatesOpen, setCoordinatesOpen] = useState(Platform.OS === 'web');
  const [saving, setSaving] = useState(false);
  const [locating, setLocating] = useState(false);
  const [error, setError] = useState('');
  const mounted = useRef(true);
  useEffect(() => () => { mounted.current = false; }, []);
  const latitude = Number(lat.replace(',', '.'));
  const longitude = Number(lng.replace(',', '.'));
  const point = lat.trim() && lng.trim() && Number.isFinite(latitude) && Number.isFinite(longitude)
    && Math.abs(latitude) <= 90 && Math.abs(longitude) <= 180 ? { latitude, longitude } : null;
  const locked = saving || locating;

  function choose(next: DeliveryPoint) {
    setLat(next.latitude.toFixed(6)); setLng(next.longitude.toFixed(6)); setError('');
  }

  async function locate() {
    if (locked) return;
    setLocating(true); setError('');
    try {
      const permission = await Location.requestForegroundPermissionsAsync();
      if (permission.status !== 'granted') {
        if (mounted.current) setError('No se autorizó la ubicación. Puedes ajustar el pin o indicar las coordenadas.');
        return;
      }
      const result = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.Balanced });
      if (mounted.current) choose(result.coords);
    } catch {
      if (mounted.current) setError('No pudimos obtener tu ubicación. Ajusta el pin o indica las coordenadas.');
    } finally { if (mounted.current) setLocating(false); }
  }

  async function submit() {
    if (locked) return;
    if (!label.trim() || !address.trim() || !point) {
      setError('Indica una etiqueta, la dirección y el punto de entrega.'); return;
    }
    setSaving(true); setError('');
    try {
      await save({ label: label.trim(), address: address.trim(), instructions: instructions.trim() || null,
        lat: point.latitude, lng: point.longitude }, initial?.id);
      if (mounted.current) onSaved();
    } catch (reason) {
      if (mounted.current) setError(reason instanceof ApiError ? reason.message : 'No pudimos guardar la dirección. Inténtalo de nuevo.');
    } finally { if (mounted.current) setSaving(false); }
  }

  return <KeyboardAvoidingView style={styles.editor} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
    <View style={styles.heading}>
      <Text accessibilityRole="header" style={styles.title}>{initial ? 'Editar dirección' : 'Nueva dirección'}</Text>
      <Text style={styles.description}>Confirma el punto exacto donde recibirás tu pedido.</Text>
    </View>
    <ScrollView style={styles.scroll} contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
      <View style={styles.map}>
        <DeliveryMap point={point} onChange={choose} disabled={locked} />
      </View>
      <Text style={styles.hint}>La cotización usa el punto de entrega, no solo el texto de la dirección.</Text>
      <Pressable accessibilityRole="button" disabled={locked} accessibilityState={{ disabled: locked, busy: locating }}
        onPress={locate} style={[styles.secondary, locked && styles.disabled]}>
        <Text style={styles.secondaryText}>{locating ? 'Buscando tu ubicación…' : 'Usar mi ubicación actual'}</Text>
      </Pressable>
      <Text style={styles.label}>Etiqueta</Text>
      <TextInput accessibilityLabel="Etiqueta de la dirección" value={label} onChangeText={value => { setLabel(value); setError(''); }} maxLength={80}
        editable={!locked} placeholder="Ej. Casa" placeholderTextColor={colors.placeholder} style={styles.input} />
      <Text style={styles.label}>Dirección</Text>
      <TextInput accessibilityLabel="Dirección de entrega" value={address} onChangeText={value => { setAddress(value); setError(''); }} editable={!locked}
        placeholder="Calle, número y apartamento" placeholderTextColor={colors.placeholder} style={styles.input} />
      <Text style={styles.label}>Indicaciones para llegar · opcional</Text>
      <TextInput accessibilityLabel="Indicaciones para llegar" value={instructions} onChangeText={value => { setInstructions(value); setError(''); }}
        editable={!locked} placeholder="Portería, piso o referencia" placeholderTextColor={colors.placeholder} style={styles.input} />
      <Pressable accessibilityRole="button" accessibilityState={{ expanded: coordinatesOpen }} disabled={locked}
        style={styles.coordinateToggle} onPress={() => setCoordinatesOpen(value => !value)}>
        <Text style={styles.secondaryText}>{coordinatesOpen ? 'Ocultar coordenadas' : 'Indicar coordenadas'}</Text>
      </Pressable>
      {coordinatesOpen && <View style={styles.coordinates}>
        <View style={styles.coordinate}><Text style={styles.label}>Latitud</Text>
          <TextInput accessibilityLabel="Latitud del punto de entrega" value={lat} onChangeText={value => { setLat(value); setError(''); }} editable={!locked}
            inputMode="text" autoCapitalize="none" autoCorrect={false} placeholder="Entre −90 y 90" style={styles.input} />
        </View>
        <View style={styles.coordinate}><Text style={styles.label}>Longitud</Text>
          <TextInput accessibilityLabel="Longitud del punto de entrega" value={lng} onChangeText={value => { setLng(value); setError(''); }} editable={!locked}
            inputMode="text" autoCapitalize="none" autoCorrect={false} placeholder="Entre −180 y 180" style={styles.input} />
        </View>
      </View>}
      {error ? <Text accessibilityRole="alert" style={styles.error}>{error}</Text> : null}
    </ScrollView>
    <View style={styles.footer}>
      <Pressable accessibilityRole="button" disabled={locked} onPress={submit}
        accessibilityState={{ disabled: locked, busy: saving }} style={[styles.primary, locked && styles.disabled]}>
        <Text style={styles.primaryText}>{saving ? 'Guardando…' : 'Usar esta dirección'}</Text>
      </Pressable>
      <Pressable accessibilityRole="button" disabled={locked} onPress={onCancel} style={styles.cancel}>
        <Text style={styles.secondaryText}>Volver a mis direcciones</Text>
      </Pressable>
    </View>
  </KeyboardAvoidingView>;
}

const styles = StyleSheet.create({
  editor: { flex: 1 },
  heading: { padding: 20, paddingBottom: 12, gap: 6 },
  title: { fontFamily: bold, color: colors.ink, fontSize: 20 },
  description: { fontFamily: regular, color: colors.muted, fontSize: 13, lineHeight: 20 },
  scroll: { flex: 1 },
  content: { paddingHorizontal: 20, paddingBottom: 20, gap: 8 },
  map: { borderRadius: 18, overflow: 'hidden', backgroundColor: colors.neutral },
  hint: { fontFamily: regular, color: colors.muted, fontSize: 12, lineHeight: 18 },
  secondary: { padding: 12, borderRadius: 12, backgroundColor: colors.neutral, minHeight: 46, justifyContent: 'center', alignItems: 'center' },
  secondaryText: { fontFamily: bold, color: colors.ink, fontSize: 13 },
  label: { fontFamily: bold, color: colors.ink, fontSize: 12, marginTop: 6 },
  input: { minHeight: 48, borderWidth: 1, borderColor: colors.border, borderRadius: 12, paddingHorizontal: 12, color: colors.ink, fontFamily: regular, fontSize: 14 },
  coordinateToggle: { minHeight: 44, justifyContent: 'center' },
  coordinates: { flexDirection: 'row', gap: 12 },
  coordinate: { flex: 1, gap: 8 },
  error: { fontFamily: regular, fontSize: 13, lineHeight: 20, color: colors.error },
  footer: { padding: 16, paddingBottom: 8, gap: 4, borderTopWidth: StyleSheet.hairlineWidth, borderColor: colors.border },
  primary: { backgroundColor: colors.action, borderRadius: 16, minHeight: 52, alignItems: 'center', justifyContent: 'center' },
  primaryText: { fontFamily: bold, color: colors.onAction, fontSize: 14 },
  cancel: { minHeight: 44, justifyContent: 'center', alignItems: 'center' },
  disabled: { opacity: 0.55 },
});
