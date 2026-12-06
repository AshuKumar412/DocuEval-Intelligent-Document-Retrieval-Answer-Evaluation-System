import { useEffect, useRef, useState } from 'react';
import { Plus, Upload, Trash2, Download } from 'lucide-react';
import toast from 'react-hot-toast';
import { evaluationService } from '../services/api';

export default function DatasetManagerPage() {
  const [datasets, setDatasets] = useState([]);
  const [selected, setSelected] = useState(null);
  const [newName, setNewName] = useState('');
  const [newDesc, setNewDesc] = useState('');
  const [qText, setQText] = useState('');
  const [aText, setAText] = useState('');
  const [sourceText, setSourceText] = useState('');
  const [pagesText, setPagesText] = useState('');
  const importInputRef = useRef(null);

  const loadDatasets = async () => {
    try {
      const list = await evaluationService.listDatasets();
      setDatasets(list || []);
      if (list?.length && !selected) {
        await selectDataset(list[0].id);
      }
    } catch (err) {
      toast.error(err.message);
    }
  };

  useEffect(() => {
    loadDatasets();
  }, []);

  const selectDataset = async (id) => {
    try {
      const detail = await evaluationService.getDataset(id);
      setSelected(detail);
    } catch (err) {
      toast.error(err.message);
    }
  };

  const handleCreateDataset = async (e) => {
    e.preventDefault();
    if (!newName.trim()) return;
    try {
      const created = await evaluationService.createDataset({
        name: newName.trim(),
        description: newDesc.trim() || null,
        questions: [],
      });
      setNewName('');
      setNewDesc('');
      toast.success(`Created dataset "${created.name}"`);
      await loadDatasets();
      setSelected(created);
    } catch (err) {
      toast.error(err.message);
    }
  };

  const handleImportFile = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const dsName = file.name.replace(/\.(json|csv)$/i, '');
    try {
      const imported = await evaluationService.importDataset(dsName, 'Imported dataset', file);
      toast.success(`Imported ${imported.question_count} questions`);
      await loadDatasets();
      setSelected(imported);
    } catch (err) {
      toast.error(err.message);
    }
  };

  const handleAddQuestion = async (e) => {
    e.preventDefault();
    if (!selected || !qText.trim() || !aText.trim()) return;
    const pages = pagesText
      .split(',')
      .map((s) => parseInt(s.trim(), 10))
      .filter((n) => !Number.isNaN(n));

    const updatedQuestions = [
      ...(selected.questions || []).map((q) => ({
        question: q.question,
        expected_answer: q.expected_answer,
        expected_source: q.expected_source,
        expected_sources: q.expected_sources,
        expected_pages: q.expected_pages,
        relevant_chunk_ids: q.relevant_chunk_ids,
        reference_text: q.reference_text,
      })),
      {
        question: qText.trim(),
        expected_answer: aText.trim(),
        expected_source: sourceText.trim() || null,
        expected_pages: pages,
      },
    ];

    try {
      const updated = await evaluationService.updateDataset(selected.id, {
        questions: updatedQuestions,
      });
      setSelected(updated);
      setQText('');
      setAText('');
      setSourceText('');
      setPagesText('');
      toast.success('Question added');
      await loadDatasets();
    } catch (err) {
      toast.error(err.message);
    }
  };

  const handleDeleteQuestion = async (idx) => {
    if (!selected) return;
    const updatedQuestions = selected.questions
      .filter((_, i) => i !== idx)
      .map((q) => ({
        question: q.question,
        expected_answer: q.expected_answer,
        expected_source: q.expected_source,
        expected_sources: q.expected_sources,
        expected_pages: q.expected_pages,
        relevant_chunk_ids: q.relevant_chunk_ids,
        reference_text: q.reference_text,
      }));
    try {
      const updated = await evaluationService.updateDataset(selected.id, {
        questions: updatedQuestions,
      });
      setSelected(updated);
      await loadDatasets();
    } catch (err) {
      toast.error(err.message);
    }
  };

  const handleDeleteDataset = async (id) => {
    try {
      await evaluationService.deleteDataset(id);
      if (selected?.id === id) setSelected(null);
      toast.success('Dataset deleted');
      await loadDatasets();
    } catch (err) {
      toast.error(err.message);
    }
  };

  const exportJson = () => {
    if (!selected) return;
    const blob = new Blob([JSON.stringify(selected.questions || [], null, 2)], {
      type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${selected.name}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Evaluation Dataset Manager</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Create, import (CSV/JSON), edit, and export ground-truth QA evaluation datasets.
          </p>
        </div>
        <div>
          <input
            ref={importInputRef}
            type="file"
            accept=".json,.csv"
            className="hidden"
            onChange={handleImportFile}
          />
          <button
            type="button"
            onClick={() => importInputRef.current?.click()}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700"
          >
            <Upload className="h-4 w-4" /> Import CSV / JSON
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="space-y-4">
          <form
            onSubmit={handleCreateDataset}
            className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3"
          >
            <div className="text-xs font-semibold uppercase text-slate-500">New Dataset</div>
            <input
              type="text"
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              placeholder="Dataset name"
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            />
            <input
              type="text"
              value={newDesc}
              onChange={(e) => setNewDesc(e.target.value)}
              placeholder="Description (optional)"
              className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            />
            <button
              type="submit"
              className="w-full inline-flex items-center justify-center gap-2 px-4 py-2 rounded-lg bg-slate-900 dark:bg-indigo-600 text-white text-sm font-medium"
            >
              <Plus className="h-4 w-4" /> Create Dataset
            </button>
          </form>

          <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-2">
            <div className="text-xs font-semibold uppercase text-slate-500">Datasets</div>
            {datasets.length === 0 ? (
              <p className="text-xs text-slate-400">No datasets yet.</p>
            ) : (
              datasets.map((d) => (
                <div
                  key={d.id}
                  onClick={() => selectDataset(d.id)}
                  className={`p-3 rounded-lg cursor-pointer flex items-center justify-between text-xs ${
                    selected?.id === d.id
                      ? 'bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 font-medium'
                      : 'hover:bg-slate-100 dark:hover:bg-slate-800'
                  }`}
                >
                  <div>
                    <div>{d.name}</div>
                    <div className="text-slate-400">{d.question_count} questions</div>
                  </div>
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      handleDeleteDataset(d.id);
                    }}
                    className="text-slate-400 hover:text-rose-600"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="lg:col-span-2 space-y-4">
          {!selected ? (
            <div className="p-10 text-center rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-sm text-slate-500">
              Select or create a dataset to manage evaluation questions.
            </div>
          ) : (
            <>
              <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex items-center justify-between">
                <div>
                  <h2 className="font-semibold text-base">{selected.name}</h2>
                  <p className="text-xs text-slate-500">{selected.question_count} questions</p>
                </div>
                <button
                  type="button"
                  onClick={exportJson}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 text-xs font-medium"
                >
                  <Download className="h-3.5 w-3.5" /> Export JSON
                </button>
              </div>

              <form
                onSubmit={handleAddQuestion}
                className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3"
              >
                <div className="text-xs font-semibold uppercase text-slate-500">Add Question</div>
                <input
                  type="text"
                  value={qText}
                  onChange={(e) => setQText(e.target.value)}
                  placeholder="Question"
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
                />
                <textarea
                  value={aText}
                  onChange={(e) => setAText(e.target.value)}
                  placeholder="Expected reference answer"
                  rows={2}
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
                />
                <div className="grid grid-cols-2 gap-3">
                  <input
                    type="text"
                    value={sourceText}
                    onChange={(e) => setSourceText(e.target.value)}
                    placeholder="Expected source filename (e.g. policy.pdf)"
                    className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
                  />
                  <input
                    type="text"
                    value={pagesText}
                    onChange={(e) => setPagesText(e.target.value)}
                    placeholder="Expected pages (comma-separated, e.g. 1, 2)"
                    className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
                  />
                </div>
                <button
                  type="submit"
                  className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-indigo-600 text-white text-xs font-medium hover:bg-indigo-700"
                >
                  <Plus className="h-3.5 w-3.5" /> Add Question
                </button>
              </form>

              <div className="space-y-2">
                {(selected.questions || []).map((q, idx) => (
                  <div
                    key={q.id || idx}
                    className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-sm flex justify-between gap-4"
                  >
                    <div className="space-y-1">
                      <div className="font-medium">{q.question}</div>
                      <div className="text-xs text-slate-600 dark:text-slate-300">
                        Expected: {q.expected_answer}
                      </div>
                      <div className="text-xs text-slate-400">
                        Source: {q.expected_source || 'Any'} · Pages:{' '}
                        {q.expected_pages?.length ? q.expected_pages.join(', ') : 'Any'}
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={() => handleDeleteQuestion(idx)}
                      className="text-slate-400 hover:text-rose-600 self-start"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
