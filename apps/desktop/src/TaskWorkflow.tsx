import { useState } from 'react';
import { invoke } from '@tauri-apps/api/core';
import { Check, CircleHelp, Play, ShieldCheck } from 'lucide-react';
import type { ArtifactDocument, Employee, Task, WorkflowPlan } from '@nexkore/contracts';
import { Button } from '@nexkore/ui';

async function requestRuntime<T>(method: string, payload: Record<string, unknown>): Promise<T> {
  return invoke<T>('runtime_request', { method, payload });
}

export function TaskWorkflowAction({ task, employees, onChanged }: { task: Task; employees: Employee[]; onChanged: () => Promise<void> }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [plan, setPlan] = useState<WorkflowPlan | null>(null);
  const [document, setDocument] = useState<ArtifactDocument | null>(null);
  const [feedback, setFeedback] = useState('');

  async function run(action: () => Promise<void>) {
    setBusy(true); setError('');
    try { await action(); } catch (cause) { setError(String(cause)); }
    finally { setBusy(false); }
  }
  const isRoot = !task.parentTaskId;
  let action = null;
  if (isRoot && (task.status === 'draft' || task.status === 'running')) {
    action = <Button tone="primary" disabled={busy} onClick={() => void run(async () => { await requestRuntime('manager.auto_run', { taskId: task.id }); await onChanged(); })}><Play size={13}/>{busy ? 'Alex is coordinating…' : task.status === 'draft' ? 'Start with Alex' : 'Resume with Alex'}</Button>;
  }

  return <div className="task-actions">{action}{task.hasIncompleteDependency && !isRoot && task.status === 'assigned' && <small className="subtle task-hint">Alex is waiting for a prerequisite to complete</small>}{!isRoot && !['completed','canceled'].includes(task.status) && !task.hasIncompleteDependency && <small className="subtle task-hint">{task.status==='failed'?'Alex recorded a blocker; resume from the parent task.':'Managed by Alex'}</small>}{error && <small className="form-error task-error">{error}</small>}
    {plan && <div className="modal-backdrop" role="presentation"><div className="modal workflow-modal" role="dialog" aria-modal="true" aria-labelledby="plan-title"><header><div><div className="eyebrow">ALEX'S WORKFLOW PLAN</div><h2 id="plan-title">Review before delegation</h2><p>Nothing will be assigned until you approve this plan.</p></div><button className="icon-button" onClick={() => setPlan(null)} aria-label="Close">×</button></header><div className="workflow-plan-list">{plan.tasks.map((item,index)=>{const workers=(item.assignee_ids?.length?item.assignee_ids:[item.assignee_id]).map(id=>employees.find(e=>e.id===id)).filter(Boolean);return <article className="workflow-plan-item" key={`${index}-${item.title}`}><div className="workflow-plan-index">{index+1}</div><div className="workflow-plan-copy"><b>{item.title}{item.final_deliverable&&<span className="final-deliverable-chip">FINAL FILE</span>}</b><p>{item.description}</p><small>{workers.map(worker=>`${worker!.name} · ${worker!.role}`).join(' + ')} · {item.priority} priority{item.depends_on.length?` · after ${item.depends_on.map(i=>`#${i+1}`).join(', ')}`:''}</small></div></article>})}</div><div className="modal-note"><ShieldCheck/> Each assignment uses one or two enabled workers. Paired workers coordinate through a handoff and review. Alex marks which task output is delivered as a final file.</div>{error&&<div className="form-error">{error}</div>}<footer><Button disabled={busy} onClick={()=>void run(async()=>{await requestRuntime('manager.resolve_plan',{planId:plan.id,approve:false});setPlan(null);await onChanged()})}>Reject plan</Button><Button tone="primary" disabled={busy} onClick={()=>void run(async()=>{await requestRuntime('manager.resolve_plan',{planId:plan.id,approve:true});setPlan(null);await onChanged()})}><Check size={14}/>{busy?'Saving…':'Approve and assign'}</Button></footer></div></div>}
    {document && <div className="modal-backdrop" role="presentation"><div className="modal workflow-modal review-modal" role="dialog" aria-modal="true" aria-labelledby="review-title"><header><div><div className="eyebrow">SPECIALIST DELIVERABLE</div><h2 id="review-title">{document.artifact.name}</h2><p>Read the generated output before accepting it.</p></div><button className="icon-button" onClick={()=>{setDocument(null);setFeedback('')}} aria-label="Close">×</button></header><pre className="deliverable-preview">{document.content}</pre><label htmlFor={`feedback-${task.id}`}>Revision request <span>Optional if approving</span></label><textarea id={`feedback-${task.id}`} rows={3} value={feedback} onChange={e=>setFeedback(e.target.value)} placeholder="Tell the specialist what to change if this needs revision"/><div className="modal-note"><CircleHelp/> Approving marks this deliverable reviewed. The parent assignment completes only when every specialist deliverable is approved.</div>{error&&<div className="form-error">{error}</div>}<footer><Button disabled={busy||!feedback.trim()} onClick={()=>void run(async()=>{await requestRuntime('task.review',{taskId:task.id,approve:false,feedback});setDocument(null);setFeedback('');await onChanged()})}>Request revision</Button><Button tone="primary" disabled={busy} onClick={()=>void run(async()=>{await requestRuntime('task.review',{taskId:task.id,approve:true,feedback:''});setDocument(null);await onChanged()})}><Check size={14}/>{busy?'Saving…':'Approve deliverable'}</Button></footer></div></div>}
  </div>;
}
