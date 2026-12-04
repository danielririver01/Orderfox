import { Text, View } from 'react-native';
import type { HubLocationProps } from './hub-location-map';
import { s } from './hub-ui';

export default function HubLocationMap(_props: HubLocationProps) {
  return <View><Text style={[s.body, { marginBottom: 16 }]}>Indica las coordenadas exactas del comercio. En la app móvil también puedes ajustar el pin en el mapa.</Text></View>;
}
