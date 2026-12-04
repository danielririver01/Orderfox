import { Platform, StyleSheet, Text, View } from 'react-native';
import { isRunningInExpoGo } from 'expo';
import MapView, { Marker } from 'react-native-maps';
import { s } from './hub-ui';

export type HubPoint = { latitude: number; longitude: number };
export type HubLocationProps = { point: HubPoint | null; onChange: (point: HubPoint) => void; disabled?: boolean };
export default function HubLocationMap({ point, onChange, disabled }: HubLocationProps) {
  if (Platform.OS === 'android' && !isRunningInExpoGo() && !process.env.EXPO_PUBLIC_GOOGLE_MAPS_ANDROID_API_KEY) {
    return <Text style={s.body}>El mapa no está disponible en esta versión. Indica las coordenadas exactas del comercio.</Text>;
  }
  return <View><MapView style={styles.map} initialRegion={{ ...(point || { latitude: 5.422, longitude: -75.702 }), latitudeDelta: .025, longitudeDelta: .025 }}
    onPress={event => { if (!disabled) onChange(event.nativeEvent.coordinate); }} scrollEnabled={!disabled} zoomEnabled={!disabled}
    rotateEnabled={false} pitchEnabled={false} showsUserLocation={false}>
    {point && <Marker coordinate={point} title="Ubicación del comercio" draggable={!disabled}
      onDragEnd={event => onChange(event.nativeEvent.coordinate)} pinColor="#526b2b" />}
  </MapView><Text style={s.body}>Toca el mapa o mueve el pin hasta la ubicación de tu comercio.</Text></View>;
}
const styles = StyleSheet.create({ map: { width: '100%', height: 230, marginBottom: 10 } });
