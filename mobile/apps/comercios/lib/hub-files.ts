import * as DocumentPicker from 'expo-document-picker';
import { File, Paths } from 'expo-file-system';
import * as Sharing from 'expo-sharing';
import { Platform } from 'react-native';
import { receiptBytes, type DocumentKind, type SelectedDocument } from './hub-api';
import { validateDocument } from './hub-documents';
export { dossierForm, validateDocument } from './hub-documents';

export async function pickDocument(kind: DocumentKind): Promise<SelectedDocument | null> {
  const result = await DocumentPicker.getDocumentAsync({
    type: kind === 'selfie' ? ['image/jpeg', 'image/png'] : ['application/pdf', 'image/jpeg', 'image/png'],
    // Android entrega un content:// autorizado por el selector. En Expo Go, la
    // copia global de DocumentPicker queda fuera del sandbox de FileSystem.
    multiple: false, copyToCacheDirectory: Platform.OS !== 'android',
  });
  if (result.canceled) return null;
  const asset = result.assets[0];
  const file = new File(asset.uri);
  const selected = { uri: asset.uri, name: asset.name, mimeType: asset.mimeType || file.type, size: asset.size ?? file.size, file };
  try { validateDocument(kind, selected); }
  catch (error) { releaseDocument(selected); throw error; }
  return selected;
}

export function releaseDocument(doc: SelectedDocument) {
  // Solo la copia de DocumentPicker dentro de nuestra caché; nunca el original.
  if (doc.uri.startsWith(Paths.cache.uri) && doc.uri.includes('/DocumentPicker/')) {
    const file = new File(doc.uri);
    if (file.exists) file.delete();
  }
}

export async function saveReceipt(id: number, getToken: () => Promise<string>) {
  if (!await Sharing.isAvailableAsync()) throw new Error('Este dispositivo no permite abrir o guardar la constancia');
  const bytes = await receiptBytes(id, getToken);
  const file = new File(Paths.cache, `velzia-constancia-${id}-${Date.now()}.pdf`);
  try {
    file.write(bytes);
    await Sharing.shareAsync(file.uri, { mimeType: 'application/pdf', UTI: 'com.adobe.pdf', dialogTitle: 'Tu constancia Velzia' });
  } finally { if (file.exists) file.delete(); }
}
