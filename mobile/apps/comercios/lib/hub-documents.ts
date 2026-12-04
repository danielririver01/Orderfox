import { Platform } from 'react-native';
import { documentKinds, type DocumentKind, type Documents, type SelectedDocument } from './hub-api';

export function validateDocument(kind: DocumentKind, doc: SelectedDocument) {
  const types = kind === 'selfie' ? ['image/jpeg', 'image/png'] : ['application/pdf', 'image/jpeg', 'image/png'];
  if (!types.includes(doc.mimeType)) throw new Error(kind === 'selfie' ? 'La selfie debe ser JPG o PNG' : 'Usa PDF, JPG o PNG');
  if (!doc.size || doc.size > 3 * 1024 * 1024) throw new Error('Cada documento debe tener contenido y pesar como máximo 3 MB');
}

export function dossierForm(name: string, documentId: string, documents: Documents): FormData {
  const body = new FormData();
  body.append('legal_name', name.trim()); body.append('document_id', documentId.trim());
  body.append('device', `Velzia Hub / ${Platform.OS} ${Platform.Version ?? ''}`.trim());
  for (const kind of documentKinds) {
    const doc = documents[kind];
    if (!doc?.file) throw new Error('Adjunta identidad y selfie');
    validateDocument(kind, doc);
    body.append(kind, doc.file, doc.name);
  }
  return body;
}
