import { useEffect, useState } from 'react';
import {
  RefreshCw,
  FileText,
  CheckCircle2,
  AlertCircle,
  Layers,
  Database,
  BarChart3,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts';
import { healthService, monitorService } from '../services/api';
import { formatSearchMode } from '../utils/labels';
import MetricCard from '../components/MetricCard';
import StatusBadge from '../components/StatusBadge';

function getFriendlyServices(deps) {
  if (!deps?.dependencies) return [];
  const d = deps.dependencies;
  return [
    {
      key: 'storage',
      name: 'Document Storage',
      status: d.sqlite?.status || 'unavailable',
      message:
        d.sqlite?.status === 'healthy'
          ? 'Your documents and workspace data are available.'
          : 'Document storage is temporarily unavailable.',
    },
    {
      key: 'search',
      name: 'Document Search Index',
      status: d.chromadb?.status || 'unavailable',
      message:
        d.chromadb?.status === 'healthy'
          ? 'Search index is ready for queries.'
          : 'Search index is temporarily unavailable.',
    },
    {
      key: 'assistant',
      name: 'AI Assistant',
      status: d.ollama?.status || 'unavailable',
      message:
        d.ollama?.status === 'healthy'
          ? 'AI assistant is ready to answer questions.'
          : 'AI assistant is temporarily unavailable.',
    },
  ];
}

export default function OverviewPage() {
  const [deps, setDeps] = useState(null);
  const [overview, setOverview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const loadAll = async () => {
    setLoading(true);
    setError(null);
    try {
      const [d, o] = await Promise.all([
        healthService.getDependencies(),
        monitorService.getOverview(),
      ]);
      setDeps(d);
      setOverview(o);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const stats = overview?.stats || {};
  const services = getFriendlyServices(deps);
  const benchmarkData = (overview?.latest_benchmark_results || []).map((r) => ({
    ...r,
    modeLabel: formatSearchMode(r.strategy),
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Overview</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Summary of your documents, recent questions, and answer quality evaluations.
          </p>
        </div>
        <button
          type="button"
          onClick={loadAll}
          disabled={loading}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700 disabled:opacity-50 transition-colors"
        >
          <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 text-rose-800 dark:text-rose-200 text-sm">
          {error}
        </div>
      )}

      {/* KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        <MetricCard
          title="Total Documents"
          value={stats.total_documents ?? 0}
          subtitle={`${stats.processed_documents ?? 0} ready · ${stats.failed_documents ?? 0} need attention`}
          icon={FileText}
        />
        <MetricCard
          title="Indexed Passages"
          value={stats.total_chunks ?? 0}
          subtitle="Searchable sections across your library"
          icon={Layers}
        />
        <MetricCard
          title="Evaluation Questions"
          value={stats.total_questions ?? 0}
          subtitle={`${stats.evaluation_runs ?? 0} evaluations completed`}
          icon={Database}
        />
        <MetricCard
          title="Ready Documents"
          value={stats.processed_documents ?? 0}
          icon={CheckCircle2}
        />
        <MetricCard
          title="Needs Attention"
          value={stats.failed_documents ?? 0}
          icon={AlertCircle}
        />
        <MetricCard
          title="Latest Evaluation"
          value={
            overview?.latest_evaluation
              ? `${Math.round((overview.latest_evaluation.recall_at_5 || 0) * 100)}% Recall`
              : 'No runs yet'
          }
          subtitle={
            overview?.latest_evaluation
              ? `Mode: ${formatSearchMode(overview.latest_evaluation.strategy)}`
              : 'No evaluation results available'
          }
          icon={BarChart3}
        />
      </div>

      {/* Service Availability */}
      {services.length > 0 && (
        <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-base">Application Status</h2>
            <StatusBadge status={deps.overall_status} />
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {services.map((svc) => (
              <div
                key={svc.key}
                className="p-3.5 rounded-lg bg-slate-50 dark:bg-slate-800/50 border border-slate-200/70 dark:border-slate-700/60 space-y-1.5"
              >
                <div className="flex items-center justify-between">
                  <span className="font-medium text-sm">{svc.name}</span>
                  <StatusBadge status={svc.status} />
                </div>
                <p className="text-xs text-slate-500 dark:text-slate-400">{svc.message}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Benchmark Chart + Recent Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm">
          <h2 className="font-semibold text-base mb-4">Search Mode Performance</h2>
          {benchmarkData.length > 0 ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={benchmarkData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.2} />
                  <XAxis dataKey="modeLabel" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 1]} tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="recall_at_5" name="Recall@5" fill="#4f46e5" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="mrr" name="MRR" fill="#0ea5e9" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="h-48 flex items-center justify-center text-sm text-slate-500 dark:text-slate-400">
              No evaluation results available. Run a comparison in Benchmark Lab.
            </div>
          )}
        </div>

        <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
          <h2 className="font-semibold text-base">Recent Documents</h2>
          {overview?.recent_documents?.length > 0 ? (
            <ul className="divide-y divide-slate-100 dark:divide-slate-800">
              {overview.recent_documents.map((d) => (
                <li key={d.id} className="py-2.5 flex items-center justify-between gap-3">
                  <div className="min-w-0">
                    <div className="text-sm font-medium truncate">{d.filename}</div>
                    <div className="text-xs text-slate-500 dark:text-slate-400">
                      {d.chunk_count} passages · {new Date(d.uploaded_at).toLocaleString()}
                    </div>
                  </div>
                  <StatusBadge status={d.status} />
                </li>
              ))}
            </ul>
          ) : (
            <div className="py-12 text-center text-sm text-slate-500 dark:text-slate-400">
              No documents uploaded yet. Go to My Documents to upload PDF, DOCX, or TXT files.
            </div>
          )}
        </div>
      </div>

      {/* Recent Queries */}
      <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm">
        <h2 className="font-semibold text-base mb-3">Recent Questions</h2>
        {overview?.recent_queries?.length > 0 ? (
          <ul className="divide-y divide-slate-100 dark:divide-slate-800">
            {overview.recent_queries.map((q) => (
              <li key={q.id} className="py-2.5 flex items-center justify-between gap-4 text-sm">
                <span className="truncate">{q.question}</span>
                <span className="text-xs text-slate-500 shrink-0">
                  {formatSearchMode(q.strategy)} · {new Date(q.created_at).toLocaleString()}
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-sm text-slate-500 dark:text-slate-400">No questions asked yet.</p>
        )}
      </div>
    </div>
  );
}
