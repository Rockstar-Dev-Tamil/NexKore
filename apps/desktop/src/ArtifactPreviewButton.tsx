import { useState } from 'react';
import { invoke } from '@tauri-apps/api/core';
import { FileText } from 'lucide-react';
import type { Artifact, ArtifactDocument } from '@nexkore/contracts';
import { Button } from '@nexkore/ui';

export function ArtifactPreviewButton({ artifact }: { artifact: Artifact }) {
  const [document, setDocument] = useState<ArtifactDocument | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function open() {
    if (!artifact.taskId) return;
    setBusy(true);
    setError('');
    try {
      setDocument(await invoke<ArtifactDocument>('runtime_request', { method: 'artifact.read', payload: { taskId: artifact.taskId } }));
    } catch (cause) {
      setError(String(cause));
    } finally {
      setBusy(false);
    }
  }

  return <>
    <Button disabled={busy || !artifact.taskId} title={!artifact.taskId ? 'This file is not linked to a task' : undefined} onClick={() => void open()}>
      <FileText size={13}/>{busy ? 'Opening…' : 'Open'}
    </Button>
    {error && <small className="form-error artifact-open-error">{error}</small>}
    {document && <div className="modal-backdrop" role="presentation" onMouseDown={e => { if (e.target === e.currentTarget) setDocument(null); }}>
      <div className="modal workflow-modal review-modal" role="dialog" aria-modal="true" aria-labelledby="artifact-title">
        <header><div><div className="eyebrow">SAVED DELIVERABLE</div><h2 id="artifact-title">{document.artifact.name}</h2><p>Stored locally in your NexKore workspace.</p></div><button className="icon-button" aria-label="Close" onClick={() => setDocument(null)}>×</button></header>
        <pre className="deliverable-preview">{document.content}</pre>
        <footer><Button onClick={() => setDocument(null)}>Close</Button></footer>
      </div>
    </div>}
  </>;
}
