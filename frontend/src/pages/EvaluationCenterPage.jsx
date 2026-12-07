import { useEffect, useState } from 'react';
import { Play, Download, CheckCircle, XCircle, RefreshCw } from 'lucide-react';
import toast from 'react-hot-toast';
import { evaluationService, reportService } from '../services/api';
import { SEARCH_MODES, formatSearchMode } from '../utils/labels';
import MetricCard from '../components/MetricCard';
import StatusBadge from '../components/StatusBadge';

export default function EvaluationCenterPage() {
  const [datasets, setDatasets] = useState([]);
  const [runs, setRuns] = useState([]);
  const [selectedDataset, setSelectedDataset] = useState('');
  const [strategy, setStrategy] = useState('hybrid_rerank');
  const [topK, setTopK] = useState(5);
  const [evaluateAnswers, setEvaluateAnswers] = useState(true);
  const [running, setRunning] = useState(false);
  const [activeRun, setActiveRun] = useState(null);
  const [results, setResults] = useState([]);
  const [failedOnly, setFailedOnly] = useState(false);
  const [enterpriseSummary, setEnterpriseSummary] = useState(null);

  const loadData = async () => {
    try {
      const [ds, r, ent] = await Promise.all([
        evaluationService.listDatasets(),
        evaluationService.listRuns(),
        evaluationService.getEnterpriseSummary().catch(() => null),
      ]);
      setDatasets(ds || []);
      setRuns(r || []);
      setEnterpriseSummary(ent);
      if (ds?.length && !selectedDataset) setSelectedDataset(ds[0].id);
      if (r?.length && !activeRun) selectRun(r[0]);
    } catch (err) {
      toast.error(err.message);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const selectRun = async (run) => {
    setActiveRun(run);
    try {
      const res = await evaluationService.getRunResults(run.id);
      setResults(res || []);
    } catch (err) {
      toast.error(err.message);
    }
  };

  const handleRunEvaluation = async (e) => {
    e.preventDefault();
    if (!selectedDataset) {
      toast.error('Create or import an evaluation dataset first.');
      return;
    }
    setRunning(true);
    try {
      const run = await evaluationService.run({
        dataset_id: selectedDataset,
        strategy,
        top_k: Number(topK),
        evaluate_answers: evaluateAnswers,
      });
      toast.success('Evaluation completed!');
      await loadData();
      await selectRun(run);
    } catch (err) {
      toast.error(err.message);
    } finally {
      setRunning(false);
    }
  };

  const filteredResults = failedOnly ? results.filter((r) => !r.passed) : results;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Evaluation Center</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Measure retrieval accuracy, faithfulness, answer correctness, and regression thresholds.
          </p>
        </div>
        <button
          type="button"
          onClick={loadData}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg border border-slate-300 dark:border-slate-700 text-sm font-medium"
        >
          <RefreshCw className="h-4 w-4" /> Refresh
        </button>
      </div>

      {/* Run Form */}
      <form
        onSubmit={handleRunEvaluation}
        className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex flex-wrap items-end gap-4"
      >
        <div className="flex-1 min-w-[200px]">
          <label className="block text-xs font-medium text-slate-500 mb-1">Dataset</label>
          <select
            value={selectedDataset}
            onChange={(e) => setSelectedDataset(e.target.value)}
            className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
          >
            {datasets.length === 0 ? (
              <option value="">No datasets available</option>
            ) : (
              datasets.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name} ({d.question_count} questions)
                </option>
              ))
            )}
          </select>
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-500 mb-1">Strategy</label>
          <select
            value={strategy}
            onChange={(e) => setStrategy(e.target.value)}
            className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
          >
            {SEARCH_MODES.map((s) => (
              <option key={s.value} value={s.value}>
                {s.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-500 mb-1">Top-K</label>
          <input
            type="number"
            min="1"
            max="20"
            value={topK}
            onChange={(e) => setTopK(e.target.value)}
            className="w-20 px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
          />
        </div>

        <label className="inline-flex items-center gap-2 text-sm pb-2 cursor-pointer">
          <input
            type="checkbox"
            checked={evaluateAnswers}
            onChange={(e) => setEvaluateAnswers(e.target.checked)}
          />
          Evaluate LLM Answers
        </label>

        <button
          type="submit"
          disabled={running || !selectedDataset}
          className="inline-flex items-center gap-2 px-5 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700 disabled:opacity-50"
        >
          <Play className="h-4 w-4" /> {running ? 'Running...' : 'Run Evaluation'}
        </button>
      </form>

      {/* Active Run Metrics */}
      {!activeRun ? (
        <div className="p-10 text-center rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-sm text-slate-500">
          No evaluation results available.
        </div>
      ) : (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3 p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
            <div className="flex items-center gap-3">
              <StatusBadge status={activeRun.status} />
              <span className="text-sm font-medium">
                Mode: {formatSearchMode(activeRun.retrieval_strategy)} · {activeRun.passed_questions}/
                {activeRun.total_questions} passed
              </span>
              {activeRun.regression_passed !== null && (
                <span
                  className={`inline-flex items-center gap-1 text-xs font-semibold px-2.5 py-0.5 rounded-full ${
                    activeRun.regression_passed
                      ? 'bg-emerald-100 text-emerald-800'
                      : 'bg-rose-100 text-rose-800'
                  }`}
                >
                  {activeRun.regression_passed ? (
                    <>
                      <CheckCircle className="h-3.5 w-3.5" /> Regression Passed
                    </>
                  ) : (
                    <>
                      <XCircle className="h-3.5 w-3.5" /> Regression Failed
                    </>
                  )}
                </span>
              )}
            </div>
            <div className="flex items-center gap-2">
              <a
                href={reportService.evaluationUrl(activeRun.id, 'csv')}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800"
              >
                <Download className="h-3.5 w-3.5" /> Export CSV
              </a>
              <a
                href={reportService.evaluationUrl(activeRun.id, 'json')}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800"
              >
                <Download className="h-3.5 w-3.5" /> Export JSON
              </a>
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
            <MetricCard title="Recall@1" value={activeRun.recall_at_1 ?? '—'} />
            <MetricCard title="Recall@3" value={activeRun.recall_at_3 ?? '—'} />
            <MetricCard title="Recall@5" value={activeRun.recall_at_5 ?? '—'} />
            <MetricCard title="Precision@5" value={activeRun.precision_at_5 ?? '—'} />
            <MetricCard title="MRR" value={activeRun.mrr ?? '—'} />
            <MetricCard
              title="Faithfulness"
              value={activeRun.faithfulness ?? 'N/A'}
              subtitle={
                activeRun.answer_correctness !== null
                  ? `Correctness: ${activeRun.answer_correctness}`
                  : 'Retrieval-only'
              }
            />
          </div>

          {/* Question-level table */}
          <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 overflow-hidden">
            <div className="p-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
              <h2 className="font-semibold text-sm">Question-Level Results ({filteredResults.length})</h2>
              <label className="inline-flex items-center gap-2 text-xs cursor-pointer">
                <input
                  type="checkbox"
                  checked={failedOnly}
                  onChange={(e) => setFailedOnly(e.target.checked)}
                />
                Show failed questions only
              </label>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="bg-slate-50 dark:bg-slate-800/60 uppercase text-slate-500">
                  <tr>
                    <th className="px-4 py-3">Question</th>
                    <th className="px-4 py-3">R@5</th>
                    <th className="px-4 py-3">P@5</th>
                    <th className="px-4 py-3">RR</th>
                    <th className="px-4 py-3">Correctness</th>
                    <th className="px-4 py-3">Faithfulness</th>
                    <th className="px-4 py-3">Latency</th>
                    <th className="px-4 py-3">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {filteredResults.map((r) => (
                    <tr key={r.id}>
                      <td className="px-4 py-3 max-w-md font-medium">{r.question_text}</td>
                      <td className="px-4 py-3">{r.recall_at_5}</td>
                      <td className="px-4 py-3">{r.precision_at_5}</td>
                      <td className="px-4 py-3">{r.reciprocal_rank}</td>
                      <td className="px-4 py-3">{r.answer_correctness ?? '—'}</td>
                      <td className="px-4 py-3">{r.faithfulness ?? '—'}</td>
                      <td className="px-4 py-3">{r.retrieval_latency_ms} ms</td>
                      <td className="px-4 py-3">
                        <StatusBadge status={r.passed ? 'PASSED' : 'FAILED'} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* History list */}
          <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
            <h2 className="font-semibold text-sm mb-3">Evaluation History</h2>
            <div className="space-y-1.5">
              {runs.map((r) => (
                <button
                  key={r.id}
                  type="button"
                  onClick={() => selectRun(r)}
                  className={`w-full text-left px-3 py-2 rounded-lg text-xs flex items-center justify-between ${
                    activeRun?.id === r.id
                      ? 'bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 font-medium'
                      : 'hover:bg-slate-100 dark:hover:bg-slate-800'
                  }`}
                >
                  <span>
                    {formatSearchMode(r.retrieval_strategy)} · R@5: {r.recall_at_5 ?? '—'} · MRR: {r.mrr ?? '—'}
                  </span>
                  <span className="text-slate-400">{new Date(r.created_at).toLocaleString()}</span>
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Enterprise 50-Question Benchmark Summary */}
      {enterpriseSummary?.available && (
        <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 overflow-hidden shadow-sm">
          <div className="px-5 py-4 border-b border-slate-200 dark:border-slate-800 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="font-semibold text-base">Enterprise Benchmark Overview</h2>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                {enterpriseSummary.dataset?.documents ?? 18} enterprise documents ·{' '}
                {enterpriseSummary.dataset?.questions ?? 50} verified questions · Top-{enterpriseSummary.top_k ?? 4} search modes
              </p>
            </div>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="text-xs uppercase text-slate-500 bg-slate-50 dark:bg-slate-950">
                <tr>
                  <th className="px-4 py-3">Search Mode</th>
                  <th className="px-4 py-3">Recall@4</th>
                  <th className="px-4 py-3">Precision@4</th>
                  <th className="px-4 py-3">MRR</th>
                  <th className="px-4 py-3">NDCG@4</th>
                  <th className="px-4 py-3">Citation Verification</th>
                  <th className="px-4 py-3">Avg Speed</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {Object.values(enterpriseSummary.strategies || {}).map((s) => (
                  <tr key={s.strategy}>
                    <td className="px-4 py-3 font-medium">{formatSearchMode(s.strategy)}</td>
                    <td className="px-4 py-3">{s.recall_at_4}</td>
                    <td className="px-4 py-3">{s.precision_at_4}</td>
                    <td className="px-4 py-3">{s.mrr}</td>
                    <td className="px-4 py-3">{s.ndcg_at_4}</td>
                    <td className="px-4 py-3">{s.citation_verification_rate}</td>
                    <td className="px-4 py-3">{s.latency?.avg_ms ?? '—'} ms</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
