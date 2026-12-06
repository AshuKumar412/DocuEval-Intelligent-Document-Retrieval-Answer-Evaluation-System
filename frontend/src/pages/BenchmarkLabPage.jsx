import { useEffect, useState } from 'react';
import { Play, Download, Award } from 'lucide-react';
import toast from 'react-hot-toast';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Legend,
} from 'recharts';
import { benchmarkService, evaluationService, reportService } from '../services/api';
import { formatSearchMode } from '../utils/labels';

export default function BenchmarkLabPage() {
  const [datasets, setDatasets] = useState([]);
  const [selectedDataset, setSelectedDataset] = useState('');
  const [topK, setTopK] = useState(5);
  const [evaluateAnswers, setEvaluateAnswers] = useState(false);
  const [running, setRunning] = useState(false);
  const [benchmark, setBenchmark] = useState(null);

  const loadInitial = async () => {
    try {
      const [ds, latest] = await Promise.all([
        evaluationService.listDatasets(),
        benchmarkService.compare(),
      ]);
      setDatasets(ds || []);
      if (ds?.length && !selectedDataset) setSelectedDataset(ds[0].id);
      if (latest) setBenchmark(latest);
    } catch (err) {
      toast.error(err.message);
    }
  };

  useEffect(() => {
    loadInitial();
  }, []);

  const handleRunBenchmark = async (e) => {
    e.preventDefault();
    if (!selectedDataset) {
      toast.error('Please create an evaluation dataset first.');
      return;
    }
    setRunning(true);
    try {
      const res = await benchmarkService.run({
        dataset_id: selectedDataset,
        strategies: ['simple', 'semantic', 'hybrid', 'hybrid_rerank'],
        top_k: Number(topK),
        evaluate_answers: evaluateAnswers,
      });
      setBenchmark(res);
      toast.success('4-strategy benchmark completed!');
    } catch (err) {
      toast.error(err.message);
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Benchmark Lab</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
          Compare Simple Chunking, Semantic Chunking, Hybrid Search, and Hybrid + Reranking on identical datasets.
        </p>
      </div>

      <form
        onSubmit={handleRunBenchmark}
        className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm flex flex-wrap items-end gap-4"
      >
        <div className="flex-1 min-w-[220px]">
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
          Include LLM Answer Evaluation
        </label>
        <button
          type="submit"
          disabled={running || !selectedDataset}
          className="inline-flex items-center gap-2 px-5 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700 disabled:opacity-50"
        >
          <Play className="h-4 w-4" /> {running ? 'Benchmarking...' : 'Run 4-Strategy Benchmark'}
        </button>
      </form>

      {!benchmark ? (
        <div className="p-10 text-center rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-sm text-slate-500">
          No evaluation results available. Run a benchmark to compare strategies.
        </div>
      ) : (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap gap-2">
              {Object.entries(benchmark.best_per_metric || {}).map(([metric, winner]) => (
                <span
                  key={metric}
                  className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 text-xs font-medium"
                >
                  <Award className="h-3.5 w-3.5" /> Best {metric}: <strong>{formatSearchMode(winner)}</strong>
                </span>
              ))}
            </div>
            <div className="flex gap-2">
              <a
                href={reportService.benchmarkUrl(benchmark.id, 'csv')}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 text-xs font-medium"
              >
                <Download className="h-3.5 w-3.5" /> Export CSV
              </a>
              <a
                href={reportService.benchmarkUrl(benchmark.id, 'json')}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 text-xs font-medium"
              >
                <Download className="h-3.5 w-3.5" /> Export JSON
              </a>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
              <h2 className="font-semibold text-sm mb-4">Retrieval Quality Comparison</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={benchmark.results}>
                    <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                    <XAxis dataKey="strategy" tick={{ fontSize: 12 }} />
                    <YAxis domain={[0, 1]} tick={{ fontSize: 12 }} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="recall_at_5" name="Recall@5" fill="#4f46e5" />
                    <Bar dataKey="precision_at_5" name="Precision@5" fill="#06b6d4" />
                    <Bar dataKey="mrr" name="MRR" fill="#10b981" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
              <h2 className="font-semibold text-sm mb-4">Average Retrieval Latency (ms)</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={benchmark.results}>
                    <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                    <XAxis dataKey="strategy" tick={{ fontSize: 12 }} />
                    <YAxis tick={{ fontSize: 12 }} />
                    <Tooltip />
                    <Bar dataKey="avg_retrieval_latency_ms" name="Retrieval Latency (ms)" fill="#f59e0b" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="bg-slate-50 dark:bg-slate-800/60 uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Strategy</th>
                  <th className="px-4 py-3">Recall@1</th>
                  <th className="px-4 py-3">Recall@3</th>
                  <th className="px-4 py-3">Recall@5</th>
                  <th className="px-4 py-3">Precision@5</th>
                  <th className="px-4 py-3">MRR</th>
                  <th className="px-4 py-3">Correctness</th>
                  <th className="px-4 py-3">Faithfulness</th>
                  <th className="px-4 py-3">Ret. Latency</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {benchmark.results.map((r) => (
                  <tr key={r.id}>
                    <td className="px-4 py-3 font-semibold">{formatSearchMode(r.strategy)}</td>
                    <td className="px-4 py-3">{r.recall_at_1 ?? '—'}</td>
                    <td className="px-4 py-3">{r.recall_at_3 ?? '—'}</td>
                    <td className="px-4 py-3">{r.recall_at_5 ?? '—'}</td>
                    <td className="px-4 py-3">{r.precision_at_5 ?? '—'}</td>
                    <td className="px-4 py-3">{r.mrr ?? '—'}</td>
                    <td className="px-4 py-3">{r.answer_correctness ?? '—'}</td>
                    <td className="px-4 py-3">{r.faithfulness ?? '—'}</td>
                    <td className="px-4 py-3">{r.avg_retrieval_latency_ms} ms</td>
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
