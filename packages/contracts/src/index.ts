export type TaskStatus = 'draft' | 'queued' | 'assigned' | 'running' | 'waiting_for_input' | 'blocked' | 'needs_review' | 'completed' | 'failed' | 'canceled';
export type Employee = { id: string; name: string; role: string; department: string; managerId: string | null; status: 'available' | 'working' | 'offline'; specialty: string; color: string };
export type Task = { id: string; title: string; description: string; acceptanceCriteria?: string; dueAt?: string | null; milestone?: string; estimateHours?: number | null; workspaceFiles?: string[]; status: TaskStatus; priority: 'low' | 'medium' | 'high'; assigneeId: string | null; workerIds?: string[]; isFinalDeliverable?: boolean; parentTaskId?: string | null; hasIncompleteDependency?: boolean; retryAvailable?: boolean; createdAt: string; updatedAt: string };
export type WorkflowPlanTask = { title: string; description: string; acceptance_criteria: string[]; milestone: string; estimate_hours: number; due_in_days: number | null; assignee_id: string; assignee_ids: string[]; final_deliverable: boolean; priority: 'low' | 'medium' | 'high'; depends_on: number[] };
export type WorkflowPlan = { id: string; status: 'pending_approval' | 'approved' | 'rejected'; tasks: WorkflowPlanTask[]; createdAt: string };
export type AgentProfile = { id: string; name: string; role: string; specialty: string; manager_id: string | null; department: string; instructions: string; capabilities: string[]; tools: string[]; model_override: string | null; provider_id: string | null; enabled: boolean };
export type AgentMessage = { id: string; task_id: string | null; sender_id: string | null; recipient_id: string; purpose: string; body: string; response: string | null; status: string; created_at: string; responded_at: string | null; sender_name: string | null; recipient_name: string };
export type ProviderStatus = { configured: boolean; ready: boolean; providerId?: string; providerType?: 'openai_compatible'|'anthropic'|'gemini'; label: string | null; model: string | null; baseUrl: string | null; credentialSaved: boolean; credentialStoreError?: string | null; requiresApiKey?: boolean };
export type ProviderProfile = { providerId: string; providerType: 'openai_compatible'|'anthropic'|'gemini'; label: string; baseUrl: string; model: string; requiresApiKey: boolean; credentialSaved: boolean; credentialStoreError?: string | null; isDefault: boolean };
export type ActivityItem = { id: string; task_id: string | null; actor_id: string | null; event_type: string; created_at: string; payload: Record<string, string | number | boolean | null> };
export type ArtifactDocument = { artifact: Artifact; content: string };
export type Artifact = { id: string; name: string; mimeType: string; path: string; taskId: string | null; createdAt: string };
export type ProviderMetadata = { id: string; name: string; kind: 'cloud' | 'local' | 'custom'; configured: boolean };
export type ExecutionStatus = 'idle' | 'starting' | 'running' | 'stopping' | 'unavailable' | 'error';
export type TaskEventType = 'task_created' | 'task_assigned' | 'task_started' | 'task_progress' | 'task_blocked' | 'task_artifact_created' | 'task_review_requested' | 'task_completed' | 'task_failed' | 'task_canceled' | 'approval_requested' | 'approval_resolved';
export type TaskEvent = { id: string; taskId: string; type: TaskEventType; occurredAt: string; actorId: string | null; payload: Record<string, string | number | boolean | null> };
export const ALLOWED_TASK_TRANSITIONS: Record<TaskStatus, readonly TaskStatus[]> = {
 draft:['queued','canceled'], queued:['assigned','canceled'], assigned:['running','queued','canceled'], running:['waiting_for_input','blocked','needs_review','completed','failed','canceled'], waiting_for_input:['running','blocked','canceled'], blocked:['queued','assigned','canceled'], needs_review:['running','completed','failed','canceled'], completed:[], failed:['queued'], canceled:[]
};
export function canTransitionTask(from: TaskStatus, to: TaskStatus): boolean { return ALLOWED_TASK_TRANSITIONS[from].includes(to); }
export function transitionTask(task: Task, to: TaskStatus, now = new Date().toISOString()): Task {
 if (!canTransitionTask(task.status, to)) throw new Error(`Invalid task transition: ${task.status} → ${to}`);
 return { ...task, status: to, updatedAt: now };
}
