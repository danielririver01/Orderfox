import { StyleSheet, View } from 'react-native';
import { operationsColors as c } from '@velzia/ui/src/operations-theme';

/** Iconos decorativos del diseño aprobado, dibujados con primitivas nativas. */
export function HubDocumentIcon({ selfie }: { selfie: boolean }) {
  return <View accessible={false} accessibilityElementsHidden importantForAccessibility="no-hide-descendants" style={styles.space}>
    <View style={[styles.frame, selfie && styles.camera]}>
      {selfie ? <View style={styles.lens} /> : <><View style={styles.portrait}><View style={styles.head} /><View style={styles.shoulders} /></View><View style={styles.lines}><View style={styles.line} /><View style={styles.line} /></View></>}
    </View>
    {selfie && <View style={styles.cameraTop} />}
  </View>;
}
const styles = StyleSheet.create({
  space: { width: 26, height: 28, justifyContent: 'center' },
  frame: { width: 24, height: 19, borderWidth: 1.5, borderColor: c.graphite, borderRadius: 3, flexDirection: 'row', alignItems: 'center', padding: 3, gap: 3 },
  camera: { justifyContent: 'center', height: 18 },
  lens: { width: 9, height: 9, borderWidth: 1.5, borderColor: c.graphite, borderRadius: 6 },
  cameraTop: { position: 'absolute', width: 10, height: 4, backgroundColor: c.graphite, borderTopLeftRadius: 2, borderTopRightRadius: 2, top: 3, left: 7 },
  portrait: { width: 7, alignItems: 'center', gap: 1 },
  head: { width: 4, height: 4, borderWidth: 1, borderColor: c.graphite, borderRadius: 3 },
  shoulders: { width: 7, height: 4, borderWidth: 1, borderColor: c.graphite, borderTopLeftRadius: 4, borderTopRightRadius: 4 },
  lines: { gap: 3 }, line: { width: 6, height: 1, backgroundColor: c.graphite },
});
