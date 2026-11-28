import { useEffect, useState } from 'react';
import { invoke } from '@tauri-apps/api/core';
import { FileSearch } from 'lucide-react';

export function RuntimeDiagnostics() {
  const [path, setPath] = useState('');
  useEffect(() => { void invoke<string>('runtime_log_path').then(setPath).catch(() => setPath('Available in the desktop app only.')); }, []);
  return <section className="table-card runtime-diagnostics"><div className="card-heading"><div><h2><FileSearch size={16}/> Runtime diagnostics</h2><span>Metadata only: task IDs, request method, duration, and sanitized errors. Prompts and API keys are not logged.</span></div></div><code>{path || 'Loading log path…'}</code><p>If an action hangs, note the time and task ID. Check the matching request in this file; the terminal running <code>npm run dev</code> also shows Rust and Vite output.</p></section>;
}
