import { useEffect, useState } from 'react';
import { RefreshCw, HardDrive, ShieldCheck } from 'lucide-react';
import toast from 'react-hot-toast';
import { healthService, monitorService } from '../services/api';
import StatusBadge from '../components/StatusBadge';

function formatBytes(bytes) {
  if (!bytes) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export default function SystemMonitorPage() {
  const [deps, setDeps] = useState(null);
  const [overview, setOverview] = useState(null);
  const [integrity, setIntegrity] = useState(null);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const [d, o, integ] = await Promise.all([
        healthService.getDependencies(),
        monitorService.getOverview(),
        monitorService.getIntegrity().catch(() => null),
      ]);
      setDeps(d);
      setOverview(o);
      setIntegrity(integ);
    } catch (err) {
      toast.error(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const storage = overview?.storage || {};
  const d = deps?.dependencies || {};

  const serviceCards = deps
    ? [
        {
          key: 'app',
          title: 'Application Availability',
          status: deps.overall_status === 'unavailable' ? 'unavailable' : 'healthy',
          description: 'DocuEval workspace and web services are operational.',
        },
        {
          key: 'storage',
          title: 'Document Storage',
          status: d.sqlite?.status || 'unavailable',
          description:
            d.sqlite?.status === 'healthy'
              ? 'Your documents and evaluation history are accessible.'
              : 'Document storage is temporarily unavailable.',
        },
        {
          key: 'index',
          title: 'Search Index Availability',
          status: d.chromadb?.status || 'unavailable',
          description:
            d.chromadb?.status === 'healthy'
              ? 'Document search and passage matching are ready.'
              : 'Search index is temporarily unavailable.',
        },
        {
          key: 'ai',
          title: 'AI Assistant Availability',
          status: d.ollama?.status || 'unavailable',
          description:
            d.ollama?.status === 'healthy'
              ? 'AI assistant is ready to answer document questions.'
              : 'AI assistant is temporarily unavailable.',
        },
      ]
    : [];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">System Monitor</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Application availability, workspace storage, and document index health.
          </p>
        </div>
        <button
          type="button"
          onClick={load}
          disabled={loading}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700 disabled:opacity-50"
        >
          <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} /> Refresh
        </button>
      </div>

      {serviceCards.length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {serviceCards.map((card) => (
            <div
              key={card.key}
              className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-2 shadow-sm"
            >
              <div className="flex items-center justify-between">
                <span className="font-semibold text-sm">{card.title}</span>
                <StatusBadge status={card.status} />
              </div>
              <p className="text-xs text-slate-500 dark:text-slate-400">{card.description}</p>
            </div>
          ))}
        </div>
      )}

      <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3 shadow-sm">
        <h2 className="font-semibold text-sm flex items-center gap-2">
          <HardDrive className="h-4 w-4 text-indigo-500" /> Workspace Storage Usage
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-sm">
          <div>
            <div className="text-xs text-slate-500">Uploaded Documents</div>
            <div className="font-semibold mt-0.5">{formatBytes(storage.uploads_bytes)}</div>
          </div>
          <div>
            <div className="text-xs text-slate-500">Search Index</div>
            <div className="font-semibold mt-0.5">{formatBytes(storage.chroma_bytes)}</div>
          </div>
          <div>
            <div className="text-xs text-slate-500">Exported Reports</div>
            <div className="font-semibold mt-0.5">{formatBytes(storage.reports_bytes)}</div>
          </div>
        </div>
      </div>

      {integrity && (
        <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3 shadow-sm">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-sm flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-indigo-500" /> Document Index Health
            </h2>
            <StatusBadge
              status={integrity.healthy ? 'healthy' : 'degraded'}
              label={integrity.healthy ? 'Healthy' : 'Needs Attention'}
            />
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 text-xs">
            <div>
              <span className="text-slate-500 block">Missing Files</span>
              <span className="font-semibold text-sm">{integrity.summary.missing_source_files}</span>
            </div>
            <div>
              <span className="text-slate-500 block">In-Progress Documents</span>
              <span className="font-semibold text-sm">{integrity.summary.incomplete_ingestions}</span>
            </div>
            <div>
              <span className="text-slate-500 block">Index Sync Issues</span>
              <span className="font-semibold text-sm">
                {integrity.summary.orphaned_chunks + integrity.summary.missing_vectors}
              </span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
