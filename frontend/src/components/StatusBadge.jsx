import { CheckCircle, AlertTriangle, XCircle, Loader2, Clock } from 'lucide-react';

const STYLES = {
  healthy: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300',
  COMPLETED: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300',
  PASSED: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300',
  degraded: 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300',
  UPLOADED: 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300',
  VALIDATING: 'bg-indigo-100 text-indigo-800 dark:bg-indigo-950 dark:text-indigo-300',
  EXTRACTING: 'bg-indigo-100 text-indigo-800 dark:bg-indigo-950 dark:text-indigo-300',
  CHUNKING: 'bg-indigo-100 text-indigo-800 dark:bg-indigo-950 dark:text-indigo-300',
  EMBEDDING: 'bg-indigo-100 text-indigo-800 dark:bg-indigo-950 dark:text-indigo-300',
  INDEXING: 'bg-indigo-100 text-indigo-800 dark:bg-indigo-950 dark:text-indigo-300',
  RUNNING: 'bg-indigo-100 text-indigo-800 dark:bg-indigo-950 dark:text-indigo-300',
  unavailable: 'bg-rose-100 text-rose-800 dark:bg-rose-950 dark:text-rose-300',
  FAILED: 'bg-rose-100 text-rose-800 dark:bg-rose-950 dark:text-rose-300',
};

const PROCESSING_STATES = new Set([
  'VALIDATING',
  'EXTRACTING',
  'CHUNKING',
  'EMBEDDING',
  'INDEXING',
  'RUNNING',
]);

export default function StatusBadge({ status, label }) {
  const cls = STYLES[status] || STYLES.UPLOADED;
  const text = label || status;

  let Icon = Clock;
  if (status === 'healthy' || status === 'COMPLETED' || status === 'PASSED') Icon = CheckCircle;
  else if (status === 'degraded') Icon = AlertTriangle;
  else if (status === 'unavailable' || status === 'FAILED') Icon = XCircle;
  else if (PROCESSING_STATES.has(status)) Icon = Loader2;

  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium ${cls}`}>
      <Icon className={`h-3.5 w-3.5 ${PROCESSING_STATES.has(status) ? 'animate-spin' : ''}`} />
      {text}
    </span>
  );
}
