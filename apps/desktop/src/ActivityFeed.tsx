import { useCallback, useEffect, useState } from 'react';
import { invoke } from '@tauri-apps/api/core';
import { Activity, RefreshCw } from 'lucide-react';
import type { ActivityItem } from '@nexkore/contracts';
import { Button } from '@nexkore/ui';

export function ActivityFeed() {
  const [items, setItems] = useState<ActivityItem[]>([]);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const load = useCallback(async () => {
    setBusy(true);
    setError('');
    try { setItems(await invoke<ActivityItem[]>('runtime_request', { method: 'activity.list', payload: {} })); }
    catch (cause) { setError(String(cause)); }
    finally { setBusy(false); }
  }, []);
  useEffect(() => { void load(); }, [load]);

  return <div className="table-card">
    <div className="activity-toolbar"><span>{items.length} events</span><Button disabled={busy} onClick={() => void load()}><RefreshCw size={13}/>{busy ? 'Refreshing…' : 'Refresh'}</Button></div>
    {error && <div className="activity-error"><b>Local activity is unavailable</b><p>{error}</p></div>}
    {items.length ? items.map(item => <article className="activity-row" key={item.id}><div className="activity-icon"><Activity size={15}/></div><div><b>{item.event_type.replaceAll('_', ' ')}</b><small>{item.payload?.title ? String(item.payload.title) : item.payload?.name ? String(item.payload.name) : item.task_id ?? 'Workspace event'}</small></div><time>{new Date(item.created_at).toLocaleString()}</time></article>) : !error && !busy ? <div className="empty-state"><div className="empty-icon"><Activity/></div><h3>No activity recorded</h3><p>Task plans, assignments, outputs and review decisions appear here.</p></div> : null}
  </div>;
}
