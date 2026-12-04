import * as DocumentPicker from 'expo-document-picker';
import { receiptBytes, type DocumentKind, type SelectedDocument } from './hub-api';
import { validateDocument } from './hub-documents';
export { dossierForm, validateDocument } from './hub-documents';

export async function pickDocument(kind: DocumentKind): Promise<SelectedDocument | null> {
  const result = await DocumentPicker.getDocumentAsync({
    type: kind === 'selfie' ? ['image/jpeg', 'image/png'] : ['application/pdf', 'image/jpeg', 'image/png'],
    multiple: false, base64: false,
  });
  if (result.canceled) return null;
  const asset = result.assets[0];
  if (!asset.file) throw new Error('No pudimos leer el archivo seleccionado');
  const selected = { uri: asset.uri, name: asset.name, mimeType: asset.file.type, size: asset.file.size, file: asset.file };
  try { validateDocument(kind, selected); }
  catch (error) { releaseDocument(selected); throw error; }
  return selected;
}

export function releaseDocument(doc: SelectedDocument) { if (doc.uri.startsWith('blob:')) URL.revokeObjectURL(doc.uri); }

export async function saveReceipt(id: number, getToken: () => Promise<string>) {
  const bytes = await receiptBytes(id, getToken);
  const url = URL.createObjectURL(new Blob([bytes as BlobPart], { type: 'application/pdf' }));
  const anchor = document.createElement('a'); anchor.href = url; anchor.download = `velzia-constancia-${id}.pdf`;
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
