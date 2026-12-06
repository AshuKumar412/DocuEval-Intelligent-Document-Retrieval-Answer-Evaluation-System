import { useEffect, useState } from 'react';
import { Save } from 'lucide-react';
import toast from 'react-hot-toast';
import { settingsService } from '../services/api';

export default function SettingsPage() {
  const [form, setForm] = useState(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    settingsService
      .get()
      .then(setForm)
      .catch((err) => toast.error(err.message));
  }, []);

  const handleChange = (key, value) => {
    setForm((prev) => ({ ...prev, [key]: value }));
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const updated = await settingsService.update({
        ...form,
        default_top_k: Number(form.default_top_k),
        default_chunk_size: Number(form.default_chunk_size),
        default_chunk_overlap: Number(form.default_chunk_overlap),
        similarity_threshold: Number(form.similarity_threshold),
        vector_weight: Number(form.vector_weight),
        bm25_weight: Number(form.bm25_weight),
        rrf_k: Number(form.rrf_k),
        min_recall_at_5: Number(form.min_recall_at_5),
        min_mrr: Number(form.min_mrr),
        min_faithfulness: Number(form.min_faithfulness),
        ollama_temperature: Number(form.ollama_temperature),
        ollama_max_tokens: Number(form.ollama_max_tokens),
      });
      setForm(updated);
      toast.success('Settings saved');
    } catch (err) {
      toast.error(err.message);
    } finally {
      setSaving(false);
    }
  };

  if (!form) {
    return <div className="p-8 text-sm text-slate-500">Loading settings...</div>;
  }

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Settings</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
          Configure local models, chunking parameters, retrieval fusion weights, and regression thresholds.
        </p>
      </div>

      <form
        onSubmit={handleSave}
        className="p-6 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-6"
      >
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-medium text-slate-500 mb-1">Ollama LLM Model</label>
            <input
              type="text"
              value={form.ollama_model}
              onChange={(e) => handleChange('ollama_model', e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-500 mb-1">Embedding Model</label>
            <input
              type="text"
              value={form.embedding_model}
              onChange={(e) => handleChange('embedding_model', e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-500 mb-1">Reranking Model</label>
            <input
              type="text"
              value={form.reranker_model}
              onChange={(e) => handleChange('reranker_model', e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-500 mb-1">Default Strategy</label>
            <select
              value={form.default_retrieval_strategy}
              onChange={(e) => handleChange('default_retrieval_strategy', e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            >
              <option value="simple">simple</option>
              <option value="semantic">semantic</option>
              <option value="hybrid">hybrid</option>
              <option value="hybrid_rerank">hybrid_rerank</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-500 mb-1">Default Top-K</label>
            <input
              type="number"
              value={form.default_top_k}
              onChange={(e) => handleChange('default_top_k', e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-500 mb-1">Similarity Threshold</label>
            <input
              type="number"
              step="0.05"
              value={form.similarity_threshold}
              onChange={(e) => handleChange('similarity_threshold', e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-500 mb-1">Chunk Size (chars)</label>
            <input
              type="number"
              value={form.default_chunk_size}
              onChange={(e) => handleChange('default_chunk_size', e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-500 mb-1">Chunk Overlap (chars)</label>
            <input
              type="number"
              value={form.default_chunk_overlap}
              onChange={(e) => handleChange('default_chunk_overlap', e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-500 mb-1">Vector Weight</label>
            <input
              type="number"
              step="0.1"
              value={form.vector_weight}
              onChange={(e) => handleChange('vector_weight', e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-500 mb-1">BM25 Weight</label>
            <input
              type="number"
              step="0.1"
              value={form.bm25_weight}
              onChange={(e) => handleChange('bm25_weight', e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-500 mb-1">Min Recall@5 Threshold</label>
            <input
              type="number"
              step="0.05"
              value={form.min_recall_at_5}
              onChange={(e) => handleChange('min_recall_at_5', e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-500 mb-1">Min MRR Threshold</label>
            <input
              type="number"
              step="0.05"
              value={form.min_mrr}
              onChange={(e) => handleChange('min_mrr', e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            />
          </div>
        </div>

        <button
          type="submit"
          disabled={saving}
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700 disabled:opacity-50"
        >
          <Save className="h-4 w-4" /> {saving ? 'Saving...' : 'Save Settings'}
        </button>
      </form>
    </div>
  );
}
