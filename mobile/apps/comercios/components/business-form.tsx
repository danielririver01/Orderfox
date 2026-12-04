import { marketplaceApi, type MarketplaceCategory } from '@velzia/api-client';
import { useEffect, useState } from 'react';
import { Pressable, Text, View } from 'react-native';
import type { MerchantProfile, Hours } from '../lib/hub-api';
import { hubApi } from '../lib/hub-api';
import { HubButton, HubCheck, HubField, HubNotice, HubTitle, s } from './hub-ui';
import HubLocationMap from './hub-location-map';

const weekdays = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo'];
export function BusinessForm({ profile, onSaved, onBack }: {
  profile: MerchantProfile; onSaved: (profile: MerchantProfile) => void; onBack: () => void;
}) {
  const [address, setAddress] = useState(profile.address || '');
  const [lat, setLat] = useState(profile.lat === null ? '' : String(profile.lat));
  const [lng, setLng] = useState(profile.lng === null ? '' : String(profile.lng));
  const [selected, setSelected] = useState(profile.category_ids);
  const [hours, setHours] = useState<Hours[]>(profile.business_hours);
  const [categories, setCategories] = useState<MarketplaceCategory[]>([]);
  const [categoryError, setCategoryError] = useState(false), [attempt, setAttempt] = useState(0);
  const [categoryLoading, setCategoryLoading] = useState(true);
  const [busy, setBusy] = useState(false), [error, setError] = useState('');
  useEffect(() => {
    let active = true; setCategoryError(false); setCategoryLoading(true);
    marketplaceApi.categories().then(data => { if (active) setCategories(data); }, () => { if (active) setCategoryError(true); })
      .finally(() => { if (active) setCategoryLoading(false); });
    return () => { active = false; };
  }, [attempt]);
  const latitude = Number(lat), longitude = Number(lng);
  const validPin = !!lat.trim() && !!lng.trim() && Number.isFinite(latitude) && Number.isFinite(longitude)
    && latitude >= -90 && latitude <= 90 && longitude >= -180 && longitude <= 180;
  const point = validPin ? { latitude, longitude } : null;
  function editHour(index: number, key: 'opens_at' | 'closes_at', value: string) {
    setHours(rows => rows.map((row, i) => i === index ? { ...row, [key]: value } : row));
  }
  async function save() {
    if (busy) return;
    if (!address.trim() || !validPin || !selected.length || !hours.length) {
      setError('Completa dirección, pin, al menos una categoría y un horario.'); return;
    }
    if (hours.some(row => !/^([01]\d|2[0-3]):[0-5]\d$/.test(row.opens_at) || !/^([01]\d|2[0-3]):[0-5]\d$/.test(row.closes_at))) {
      setError('Escribe apertura y cierre en formato de 24 horas, por ejemplo 08:00.'); return;
    }
    setBusy(true); setError('');
    try {
      await hubApi.saveProfile({ address: address.trim(), lat: latitude, lng: longitude, category_ids: selected, business_hours: hours });
      onSaved(await hubApi.profile());
    } catch (error) { setError(error instanceof Error ? error.message : 'No pudimos guardar los datos'); }
    finally { setBusy(false); }
  }
  return <View style={s.content}>
    <Pressable accessibilityRole="button" disabled={busy} onPress={onBack} style={s.back}><Text style={s.backText}>← Volver</Text></Pressable>
    <HubTitle step={1} eyebrow="EMPECEMOS POR LO TUYO" title={'Cuéntanos de\ntu negocio.'}>Estos datos ayudan a tus clientes a encontrarte.</HubTitle>
    <HubField label="Nombre del comercio" value={profile.name} editable={false} />
    <HubField label="Dirección del comercio" value={address} onChangeText={setAddress} maxLength={1000} editable={!busy} autoComplete="street-address" />
    <HubLocationMap point={point} disabled={busy} onChange={value => { setLat(value.latitude.toFixed(6)); setLng(value.longitude.toFixed(6)); }} />
    <View style={s.row}><View style={s.flex}><HubField label="Latitud del comercio" value={lat} onChangeText={setLat} keyboardType="numbers-and-punctuation" editable={!busy} /></View><View style={s.flex}><HubField label="Longitud del comercio" value={lng} onChangeText={setLng} keyboardType="numbers-and-punctuation" editable={!busy} /></View></View>
    <Text style={s.label}>¿Qué ofreces?</Text>
    {categoryError ? <><HubNotice error>No pudimos cargar las categorías.</HubNotice><HubButton secondary onPress={() => setAttempt(value => value + 1)}>Reintentar categorías</HubButton></>
      : categoryLoading ? <HubNotice>Cargando categorías disponibles…</HubNotice>
        : !categories.length ? <><HubNotice>No hay categorías disponibles para el registro.</HubNotice><HubButton secondary onPress={() => setAttempt(value => value + 1)}>Volver a consultar categorías</HubButton></>
        : categories.map(category => <HubCheck key={category.id} label={category.name} checked={selected.includes(category.id)} disabled={busy}
          onPress={() => setSelected(values => values.includes(category.id) ? values.filter(id => id !== category.id) : [...values, category.id])} />)}
    <Text style={[s.label, { marginTop: 25 }]}>Horario de atención</Text>
    {weekdays.map((day, weekday) => <View key={day}>
      <HubCheck label={day} checked={hours.some(row => row.weekday === weekday)} disabled={busy} onPress={() => setHours(rows => rows.some(row => row.weekday === weekday)
        ? rows.filter(row => row.weekday !== weekday) : [...rows, { weekday, opens_at: '08:00', closes_at: '18:00' }])} />
      {hours.map((row, index) => row.weekday === weekday && <View key={index}>
        <View style={s.row}><View style={s.flex}><HubField label={`Apertura ${day}, tramo ${index + 1}`} value={row.opens_at} maxLength={5} onChangeText={value => editHour(index, 'opens_at', value)} editable={!busy} placeholder="08:00" /></View>
          <View style={s.flex}><HubField label={`Cierre ${day}, tramo ${index + 1}`} value={row.closes_at} maxLength={5} onChangeText={value => editHour(index, 'closes_at', value)} editable={!busy} placeholder="18:00" /></View></View>
        <HubButton secondary disabled={busy} onPress={() => setHours(rows => rows.filter((_, i) => i !== index))}>Quitar tramo de {day}</HubButton>
      </View>)}
      {hours.some(row => row.weekday === weekday) && <HubButton secondary disabled={busy} onPress={() => setHours(rows => [...rows, { weekday, opens_at: '08:00', closes_at: '18:00' }])}>Añadir otro tramo de {day}</HubButton>}
    </View>)}
    {!!error && <HubNotice error>{error}</HubNotice>}
    <HubButton busy={busy} disabled={categoryError || !categories.length} onPress={() => void save()}>Guardar y continuar</HubButton>
  </View>;
}
