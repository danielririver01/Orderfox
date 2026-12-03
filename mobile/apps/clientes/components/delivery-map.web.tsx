import { StyleSheet, Text, View } from 'react-native';
import type { DeliveryMapProps } from './delivery-map';
import { colors } from '../lib/colors';

export default function DeliveryMap(_props: DeliveryMapProps) {
  return <View style={styles.notice}><Text style={styles.text}>
    En la app puedes ajustar el pin en el mapa. En esta vista web usa tu ubicación actual o indica las coordenadas del punto de entrega.
  </Text></View>;
}

const styles = StyleSheet.create({
  notice: { padding: 16, borderRadius: 16, backgroundColor: colors.canvas },
  text: { fontFamily: 'Plus Jakarta Sans', color: colors.muted, fontSize: 13, lineHeight: 20 },
});
