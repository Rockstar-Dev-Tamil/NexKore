import { describe, expect, it } from 'vitest';
import { canTransitionTask, transitionTask, type Task } from '../../../packages/contracts/src/index';
const task: Task = { id:'t1', title:'Draft', description:'', status:'draft', priority:'medium', assigneeId:null, createdAt:'2026-01-01', updatedAt:'2026-01-01' };
describe('task state ownership contract', () => {
 it('allows only declared transitions', () => { expect(canTransitionTask('draft','queued')).toBe(true); expect(canTransitionTask('draft','completed')).toBe(false); });
 it('rejects direct completion and preserves task state', () => { expect(() => transitionTask(task,'completed')).toThrow('Invalid task transition'); expect(task.status).toBe('draft'); });
 it('allows a worker-authorized completion path from running', () => { expect(transitionTask({...task,status:'running'},'completed').status).toBe('completed'); });
});
