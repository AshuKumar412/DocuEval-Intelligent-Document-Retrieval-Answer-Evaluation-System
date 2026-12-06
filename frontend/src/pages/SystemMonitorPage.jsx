import { useEffect, useState } from 'react';
import { RefreshCw, HardDrive } from 'lucide-react';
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

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">System Monitor</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Dependency health, local storage usage, and recent system events.
          </p>
        </div>
        <button
          type="button"
          onClick={load}
          disabled={loading}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700"
        >
          <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} /> Refresh
        </button>
      </div>

      {deps && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {Object.entries(deps.dependencies).map(([k, dep]) => (
            <div
              key={k}
              className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-2"
            >
              <div className="flex items-center justify-between">
                <span className="font-semibold text-sm">{dep.name}</span>
                <StatusBadge status={dep.status} />
              </div>
              <p className="text-xs text-slate-500 dark:text-slate-400">{dep.message}</p>
            </div>
          ))}
        </div>
      )}

      <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3">
        <h2 className="font-semibold text-sm flex items-center gap-2">
          <HardDrive className="h-4 w-4 text-indigo-500" /> Local Storage Footprint
        </h2>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-sm">
          <div>
            <div className="text-xs text-slate-500">Uploaded Docs</div>
            <div className="font-semibold mt-0.5">{formatBytes(storage.uploads_bytes)}</div>
          </div>
          <div>
            <div className="text-xs text-slate-500">ChromaDB Vectors</div>
            <div className="font-semibold mt-0.5">{formatBytes(storage.chroma_bytes)}</div>
          </div>
          <div>
            <div className="text-xs text-slate-500">SQLite Metadata</div>
            <div className="font-semibold mt-0.5">{formatBytes(storage.sqlite_bytes)}</div>
          </div>
          <div>
            <div className="text-xs text-slate-500">Generated Reports</div>
            <div className="font-semibold mt-0.5">{formatBytes(storage.reports_bytes)}</div>
          </div>
        </div>
      </div>

      {integrity && (
        <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-sm">SQLite & ChromaDB Storage Integrity</h2>
            <StatusBadge
              status={integrity.healthy ? 'healthy' : 'degraded'}
              label={integrity.healthy ? 'Consistent' : 'Issues Detected'}
            />
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs">
            <div>
              <span className="text-slate-500 block">Missing Source Files</span>
              <span className="font-semibold text-sm">{integrity.summary.missing_source_files}</span>
            </div>
            <div>
              <span className="text-slate-500 block">Incomplete Ingestions</span>
              <span className="font-semibold text-sm">{integrity.summary.incomplete_ingestions}</span>
            </div>
            <div>
              <span className="text-slate-500 block">Orphaned Chunks</span>
              <span className="font-semibold text-sm">{integrity.summary.orphaned_chunks}</span>
            </div>
            <div>
              <span className="text-slate-500 block">Missing Vectors</span>
              <span className="font-semibold text-sm">{integrity.summary.missing_vectors}</span>
            </div>
          </div>
        </div>
      )}

      <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3">
        <h2 className="font-semibold text-sm">Recent System Events</h2>
        {overview?.recent_events?.length > 0 ? (
          <div className="divide-y divide-slate-100 dark:divide-slate-800 text-xs">
            {overview.recent_events.map((e) => (
              <div key={e.id} className="py-2.5 flex items-start justify-between gap-4">
                <div>
                  <span
                    className={`inline-block px-1.5 py-0.5 rounded font-semibold mr-2 ${
                      e.level === 'ERROR'
                        ? 'bg-rose-100 text-rose-800'
                        : 'bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300'
                    }`}
                  >
                    {e.level}
                  </span>
                  <span className="font-medium text-indigo-600 mr-2">[{e.component}]</span>
                  <span>{e.message}</span>
                </div>
                <span className="text-slate-400 shrink-0">
                  {new Date(e.created_at).toLocaleString()}
                </span>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-xs text-slate-500">No system events recorded yet.</p>
        )}
      </div>
    </div>
  );
}
