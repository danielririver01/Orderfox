import { ApiError } from '@velzia/api-client';
import { useEffect, useRef, useState } from 'react';
import { View } from 'react-native';
import { useOperationsScrollReset } from '@velzia/ui/src/operations-shell';
import { hubApi, type Agreement, type Dossier, type DocumentKind, type Documents, type MerchantProfile } from '../lib/hub-api';
import { dossierForm, pickDocument, releaseDocument, saveReceipt } from '../lib/hub-files';
import { AgreementStep } from './agreement-step';
import { ApplicationStatus } from './application-status';
import { BusinessForm } from './business-form';
import { DocumentsStep } from './documents-step';
import { HubButton, HubNotice, s } from './hub-ui';
import { HubMPConnection } from './hub-mp';
import { useMerchantSession } from './merchant-session';

type Phase = 'loading' | 'error' | 'business' | 'documents' | 'agreement' | 'status' | 'payments';
const failure = (error: unknown) => error instanceof Error ? error.message : 'No pudimos completar la operación';

export function HubOnboarding({ onExit }: { onExit: () => void }) {
  const session = useMerchantSession();
  const [phase, setPhase] = useState<Phase>('loading');
  useOperationsScrollReset(phase);
  const [profile, setProfile] = useState<MerchantProfile | null>(null), [dossier, setDossier] = useState<Dossier | null>(null);
  const [agreement, setAgreement] = useState<Agreement | null>(null), [contractError, setContractError] = useState('');
  const [name, setName] = useState(''), [documentId, setDocumentId] = useState('');
  const [documents, setDocuments] = useState<Documents>({}), [busy, setBusy] = useState(false);
  const [error, setError] = useState(''), [notice, setNotice] = useState(''), [uncertain, setUncertain] = useState(false);
  const lock = useRef(false), active = useRef(true), ownedFiles = useRef<Documents>({});
  ownedFiles.current = documents;
  function clearFiles() {
    Object.values(ownedFiles.current).forEach(doc => { if (doc) releaseDocument(doc); });
    ownedFiles.current = {}; setDocuments({});
  }
  function showRow(row: Dossier) {
    setDossier(row); setPhase(row.status === 'draft' ? 'agreement' : 'status');
  }
  async function load() {
    setPhase('loading'); setError(''); setNotice('');
    try {
      const [store, rows] = await Promise.all([hubApi.profile(), hubApi.dossiers()]);
      if (!active.current) return;
      setProfile(store); setUncertain(false);
      const latest = rows[0];
      if (latest) showRow(latest); else { setDossier(null); setPhase('business'); }
      try { const current = await hubApi.contract(); if (active.current) { setAgreement(current); setContractError(''); } }
      catch (error) { if (active.current) { setAgreement(null); setContractError(failure(error)); } }
    } catch (error) { if (active.current) { setPhase('error'); setError(failure(error)); } }
  }
  useEffect(() => {
    active.current = true; void load();
    return () => { active.current = false; Object.values(ownedFiles.current).forEach(doc => { if (doc) releaseDocument(doc); }); };
  }, []);
  async function run(action: () => Promise<void>) {
    if (lock.current) return;
    lock.current = true; setBusy(true); setError(''); setNotice('');
    try { await action(); } catch (error) { if (active.current) setError(failure(error)); }
    finally { lock.current = false; if (active.current) setBusy(false); }
  }
  async function select(kind: DocumentKind) {
    await run(async () => {
      const doc = await pickDocument(kind);
      if (!doc) return;
      if (!active.current) { releaseDocument(doc); return; }
      const previous = ownedFiles.current[kind]; if (previous) releaseDocument(previous);
      setDocuments(values => ({ ...values, [kind]: doc }));
    });
  }
  async function reconcile(id?: number) {
    try {
      const rows = await hubApi.dossiers();
      const row = id ? rows.find(item => item.id === id) : rows[0];
      if (row && active.current) { showRow(row); setProfile(await hubApi.profile()); clearFiles(); setUncertain(false); return row; }
      return null;
    } catch { if (active.current) setUncertain(true); throw new Error('No pudimos consultar el resultado. Comprueba la conexión antes de volver a enviar.'); }
  }
  async function create() {
    if (!agreement || uncertain) return;
    await run(async () => {
      try { const row = await hubApi.create(dossierForm(name, documentId, documents)); if (active.current) { clearFiles(); showRow(row); } }
      catch (error) {
        if (!(error instanceof ApiError) || error.status >= 500) {
          const row = await reconcile();
          if (row) { setNotice('Recuperamos el expediente guardado. No se duplicó la solicitud.'); return; }
        }
        throw error;
      }
    });
  }
  async function accept() {
    if (!dossier || uncertain) return;
    await run(async () => {
      try {
        const row = await hubApi.accept(dossier.id, dossier.evidence.contract.sha256);
        if (active.current) { showRow(row); setProfile(await hubApi.profile()); }
      } catch (error) {
        if (!(error instanceof ApiError) || error.status >= 500) {
          const row = await reconcile(dossier.id);
          if (row && row.status !== 'draft') { setNotice('La aceptación quedó registrada. Recuperamos su estado.'); return; }
        }
        throw error;
      }
    });
  }
  async function discard() {
    if (!dossier || uncertain) return;
    await run(async () => {
      try { await hubApi.discard(dossier.id); }
      catch (error) { const rows = await hubApi.dossiers(); if (rows.some(row => row.id === dossier.id)) throw error; }
      clearFiles(); setDossier(null); setPhase('business'); setUncertain(false);
    });
  }
  const notices = <View style={s.content}>{!!error && <HubNotice error>{error}</HubNotice>}{!!notice && <HubNotice>{notice}</HubNotice>}</View>;
  if (phase === 'payments') return <HubMPConnection onBack={() => setPhase('status')} />;
  return <>
    {phase === 'loading' && <View style={s.content}><HubNotice>Cargando tu solicitud…</HubNotice></View>}
    {phase === 'error' && <View style={s.content}><HubNotice error>{error}</HubNotice><HubButton onPress={() => void load()}>Reintentar consulta</HubButton></View>}
    {phase === 'business' && profile && <BusinessForm profile={profile} onBack={onExit}
      onSaved={value => { setProfile(value); setPhase('documents'); setError(''); }} />}
    {phase === 'documents' && <>
      {!!contractError && <View style={s.content}><HubNotice error>{contractError}. Podrás continuar cuando el acuerdo esté disponible.</HubNotice><HubButton secondary onPress={() => void run(async () => { setAgreement(await hubApi.contract()); setContractError(''); })}>Consultar acuerdo disponible</HubButton></View>}
      <DocumentsStep name={name} documentId={documentId} documents={documents} onName={setName} onDocumentId={setDocumentId} busy={busy} available={!!agreement && !uncertain}
        onPick={kind => void select(kind)} onSubmit={() => void create()} onBack={() => { if (!busy) setPhase('business'); }} />
      {uncertain && <View style={s.content}><HubNotice error>Consulta el estado antes de volver a enviar documentos.</HubNotice><HubButton onPress={() => void load()}>Consultar estado de mi solicitud</HubButton></View>}
    </>}
    {phase === 'agreement' && dossier && <AgreementStep key={dossier.id} dossier={dossier} busy={busy} uncertain={uncertain}
      onAccept={() => void accept()} onDiscard={() => void discard()} onRefresh={() => void load()} />}
    {phase === 'status' && profile && <ApplicationStatus profile={profile} dossier={dossier} busy={busy}
      onPayments={() => setPhase('payments')}
      onRefresh={() => void load()} onCorrect={() => { setPhase('business'); setError(''); }}
      onReceipt={() => dossier && void run(() => saveReceipt(dossier.id, session.getToken))} />}
    {phase !== 'error' && notices}
    {session.signOut && <View style={s.content}><HubButton secondary disabled={busy} onPress={() => void run(session.signOut!)}>Cerrar sesión</HubButton></View>}
  </>;
}
