import { useState } from 'react';
import { Search, Layers, Clock } from 'lucide-react';
import toast from 'react-hot-toast';
import { retrievalService } from '../services/api';

const STRATEGIES = [
  { value: 'simple', label: 'Simple Chunking + Vector' },
  { value: 'semantic', label: 'Semantic Chunking + Vector' },
  { value: 'hybrid', label: 'Hybrid (Vector + BM25 + RRF)' },
  { value: 'hybrid_rerank', label: 'Hybrid + Cross-Encoder Rerank' },
];

export default function RetrievalPlaygroundPage() {
  const [query, setQuery] = useState('');
  const [strategy, setStrategy] = useState('hybrid_rerank');
  const [topK, setTopK] = useState(5);
  const [compareMode, setCompareMode] = useState(false);
  const [loading, setLoading] = useState(false);
  const [singleResult, setSingleResult] = useState(null);
  const [compareResult, setCompareResult] = useState(null);

  const handleRun = async (e) => {
    e.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    try {
      if (compareMode) {
        const res = await retrievalService.compare({
          query: query.trim(),
          top_k: Number(topK),
        });
        setCompareResult(res);
        setSingleResult(null);
      } else {
        const res = await retrievalService.search({
          query: query.trim(),
          strategy,
          top_k: Number(topK),
        });
        setSingleResult(res);
        setCompareResult(null);
      }
    } catch (err) {
      toast.error(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Retrieval Playground</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
          Inspect raw retrieved chunks and genuine vector, BM25, RRF, and Cross-Encoder scores without LLM generation.
        </p>
      </div>

      <form
        onSubmit={handleRun}
        className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4"
      >
        <div className="flex flex-wrap gap-3">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Enter a test retrieval query..."
            className="flex-1 min-w-[260px] px-4 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
          />
          {!compareMode && (
            <select
              value={strategy}
              onChange={(e) => setStrategy(e.target.value)}
              className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            >
              {STRATEGIES.map((s) => (
                <option key={s.value} value={s.value}>
                  {s.label}
                </option>
              ))}
            </select>
          )}
          <input
            type="number"
            min="1"
            max="20"
            value={topK}
            onChange={(e) => setTopK(e.target.value)}
            className="w-20 px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            title="Top-K"
          />
          <button
            type="submit"
            disabled={loading || !query.trim()}
            className="inline-flex items-center gap-2 px-5 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700 disabled:opacity-50"
          >
            <Search className="h-4 w-4" /> {loading ? 'Searching...' : 'Run Retrieval'}
          </button>
        </div>

        <label className="inline-flex items-center gap-2 text-sm cursor-pointer">
          <input
            type="checkbox"
            checked={compareMode}
            onChange={(e) => setCompareMode(e.target.checked)}
          />
          <span>Compare all four retrieval strategies side by side</span>
        </label>
      </form>

      {singleResult && (
        <div className="space-y-3">
          <div className="flex items-center gap-4 text-xs text-slate-500">
            <span className="inline-flex items-center gap-1">
              <Clock className="h-3.5 w-3.5" /> Total: {singleResult.latency_ms} ms
            </span>
            <span>Embedding: {singleResult.embedding_latency_ms} ms</span>
            <span>Rerank: {singleResult.rerank_latency_ms} ms</span>
          </div>
          {singleResult.results.length === 0 ? (
            <div className="p-8 text-center rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-sm text-slate-500">
              No chunks retrieved. Upload and process documents first.
            </div>
          ) : (
            singleResult.results.map((c) => (
              <div
                key={c.chunk_id}
                className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-2"
              >
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                  <div className="font-semibold text-indigo-600 dark:text-indigo-400">
                    Rank #{c.final_rank} · {c.document_name} (
                    {c.page_number ? `Page ${c.page_number}` : 'Page N/A'})
                  </div>
                  <div className="flex flex-wrap gap-2 text-slate-500">
                    {c.vector_score !== null && <span>Vec: {c.vector_score.toFixed(4)}</span>}
                    {c.bm25_score !== null && <span>BM25: {c.bm25_score.toFixed(4)}</span>}
                    {c.rrf_score !== null && <span>RRF: {c.rrf_score.toFixed(4)}</span>}
                    {c.rerank_score !== null && <span>Rerank: {c.rerank_score.toFixed(4)}</span>}
                  </div>
                </div>
                <p className="text-sm text-slate-700 dark:text-slate-200 whitespace-pre-wrap">
                  {c.text}
                </p>
              </div>
            ))
          )}
        </div>
      )}

      {compareResult && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {Object.entries(compareResult.comparisons).map(([strat, out]) => (
            <div
              key={strat}
              className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3"
            >
              <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-2">
                <span className="font-semibold text-sm inline-flex items-center gap-1.5">
                  <Layers className="h-4 w-4 text-indigo-500" /> {strat}
                </span>
                <span className="text-xs text-slate-500">{out.latency_ms} ms</span>
              </div>
              {out.results.length === 0 ? (
                <p className="text-xs text-slate-500">No results</p>
              ) : (
                out.results.map((c) => (
                  <div
                    key={c.chunk_id}
                    className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/50 text-xs space-y-1"
                  >
                    <div className="flex justify-between font-medium">
                      <span>
                        #{c.final_rank} · {c.document_name}
                      </span>
                      <span className="text-indigo-600">{c.final_score.toFixed(4)}</span>
                    </div>
                    <p className="text-slate-600 dark:text-slate-300 line-clamp-3">{c.text}</p>
                  </div>
                ))
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
