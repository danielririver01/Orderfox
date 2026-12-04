import { ImageBackground, Pressable, StyleSheet, Text, View } from 'react-native';
import { operationsColors as c, operationsType as t } from './operations-theme';

/** M01 aprobado. La activación solo se habilita cuando el flujo real está disponible. */
export function HubWelcome({ onActivate }: { onActivate?: () => void }) {
  return <>
    <ImageBackground source={require('../assets/operations/tienda.jpg')} imageStyle={styles.photo} style={styles.hero}
      accessibilityLabel="Interior de un comercio de muestra">
      <Text style={styles.sample}>COMERCIO DE MUESTRA</Text>
      <View style={styles.sticker}><Text style={styles.stickerText}>Tu próximo{ '\n' }capítulo. ↗</Text></View>
    </ImageBackground>
    <View style={styles.content}>
      <Text style={styles.eyebrow}>MÁS CERCA. MÁS POSIBILIDADES.</Text>
      <Text accessibilityRole="header" style={styles.title}>Tu negocio.{ '\n' }En más manos.</Text>
      <Text style={styles.body}>Abre tu vitrina y conecta con los clientes de tu zona.</Text>
      <View style={styles.benefit}><Text style={styles.mark}>✓</Text><View style={styles.benefitCopy}>
        <Text style={styles.bold}>Tu identidad. Tu catálogo.</Text><Text style={styles.small}>Tu negocio sigue siendo tuyo.</Text>
      </View></View>
      <View style={styles.benefit}><Text style={styles.mark}>✓</Text><View style={styles.benefitCopy}>
        <Text style={styles.bold}>Un registro, paso a paso.</Text><Text style={styles.small}>Validación automática y ayuda cuando la necesitas.</Text>
      </View></View>
    </View>
    <View style={styles.footer}>
      <Text style={styles.note}>Sin suscripción web obligatoria.</Text>
      <Pressable accessibilityRole="button" accessibilityLabel={onActivate ? 'Activar marketplace' : 'Alta digital en preparación'} accessibilityState={{ disabled: !onActivate }} disabled={!onActivate}
        onPress={onActivate} style={({ pressed }) => [styles.button, pressed && styles.pressed]}>
        <Text style={styles.buttonText}>{onActivate ? 'Activar marketplace' : 'Alta digital en preparación'}</Text>
        {onActivate && <Text style={styles.arrow}>↗</Text>}
      </Pressable>
      {!onActivate && <Text style={styles.availability}>Te avisaremos aquí cuando puedas enviar tu solicitud.</Text>}
    </View>
  </>;
}

const styles = StyleSheet.create({
  hero: { height: 230, marginHorizontal: 16, borderRadius: 20, overflow: 'hidden', justifyContent: 'flex-end', padding: 18 },
  photo: { borderRadius: 20 },
  sample: { position: 'absolute', right: 12, top: 12, color: c.white, backgroundColor: '#15191eb3', fontFamily: t.bold, fontSize: 8, letterSpacing: .8, padding: 6, borderRadius: 4 },
  sticker: { backgroundColor: c.lime, borderRadius: 5, padding: 14, alignSelf: 'flex-start', transform: [{ rotate: '-5deg' }] },
  stickerText: { color: c.graphite, fontFamily: t.bold, fontSize: 25, lineHeight: 28, letterSpacing: -1.2 },
  content: { padding: 24 }, eyebrow: { color: c.green, fontFamily: t.bold, fontSize: 10, letterSpacing: 1 },
  title: { color: c.graphite, fontFamily: t.bold, fontSize: 36, lineHeight: 41, letterSpacing: -1.8, marginTop: 13, marginBottom: 13 },
  body: { color: c.muted, fontFamily: t.regular, fontSize: 14, lineHeight: 24, marginBottom: 15 },
  benefit: { flexDirection: 'row', gap: 12, alignItems: 'center', marginTop: 18 },
  mark: { color: c.graphite, backgroundColor: c.mist, fontSize: 18, width: 35, textAlign: 'center', paddingVertical: 8, borderRadius: 10, overflow: 'hidden' },
  benefitCopy: { flex: 1 }, bold: { fontFamily: t.bold, fontSize: 12, color: c.graphite, lineHeight: 20 },
  small: { fontFamily: t.regular, fontSize: 11, color: c.muted, marginTop: 3, lineHeight: 18 },
  footer: { paddingHorizontal: 24, paddingTop: 8, marginTop: 'auto' },
  note: { fontFamily: t.regular, color: c.muted, fontSize: 11, textAlign: 'center', marginBottom: 14 },
  button: { minHeight: 54, padding: 17, borderRadius: 12, backgroundColor: c.lime, flexDirection: 'row', gap: 12, alignItems: 'center', justifyContent: 'space-between' },
  buttonText: { fontFamily: t.bold, color: c.graphite, fontSize: 13, flexShrink: 1 }, arrow: { color: c.graphite, fontSize: 23 },
  pressed: { opacity: .8 }, availability: { textAlign: 'center', color: c.muted, fontFamily: t.regular, fontSize: 11, lineHeight: 18, marginTop: 12 },
});
