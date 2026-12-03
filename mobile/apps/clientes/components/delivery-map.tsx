import { useEffect, useRef } from 'react';
import { Platform, StyleSheet, Text, View } from 'react-native';
import { isRunningInExpoGo } from 'expo';
import MapView, { Marker } from 'react-native-maps';
import { colors } from '../lib/colors';

export type DeliveryPoint = { latitude: number; longitude: number };
export type DeliveryMapProps = { point: DeliveryPoint | null; onChange: (point: DeliveryPoint) => void; disabled?: boolean };

export default function DeliveryMap({ point, onChange, disabled }: DeliveryMapProps) {
  const map = useRef<MapView>(null);
  const available = Platform.OS !== 'android' || isRunningInExpoGo()
    || Boolean(process.env.EXPO_PUBLIC_GOOGLE_MAPS_ANDROID_API_KEY);
  useEffect(() => {
    if (point) map.current?.animateToRegion({ ...point, latitudeDelta: 0.009, longitudeDelta: 0.009 }, 250);
  }, [point?.latitude, point?.longitude]);
  if (!available) return <View style={styles.unavailable}>
    <Text style={styles.text}>El mapa no está configurado en esta versión. Puedes usar tu ubicación actual o indicar las coordenadas.</Text>
  </View>;
  return <><MapView ref={map} style={styles.map} testID="delivery-pin-map"
    initialRegion={{ ...(point ?? { latitude: 5.421, longitude: -75.73 }), latitudeDelta: 0.025, longitudeDelta: 0.025 }}
    onPress={event => { if (!disabled) onChange(event.nativeEvent.coordinate); }}
    scrollEnabled={!disabled} zoomEnabled={!disabled} rotateEnabled={false} pitchEnabled={false}
    showsUserLocation={false} showsMyLocationButton={false}>
    {point && <Marker coordinate={point} title="Punto de entrega"
      pinColor={colors.accent} />}
  </MapView><Text style={styles.hint}>Toca el mapa para elegir o cambiar el punto de entrega.</Text></>;
}

const styles = StyleSheet.create({
  map: { height: 240, width: '100%' },
  unavailable: { padding: 20, minHeight: 110, justifyContent: 'center', backgroundColor: colors.canvas },
  text: { fontFamily: 'Plus Jakarta Sans', fontSize: 13, lineHeight: 20, color: colors.muted },
  hint: { fontFamily: 'Plus Jakarta Sans', fontSize: 12, lineHeight: 18, color: colors.muted, padding: 10 },
});
