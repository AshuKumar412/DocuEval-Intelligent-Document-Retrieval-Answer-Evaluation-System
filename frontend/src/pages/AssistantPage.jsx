import { useEffect, useState } from 'react';
import {
  Send,
  Plus,
  Trash2,
  ShieldCheck,
  AlertTriangle,
  FileText,
  Loader2,
} from 'lucide-react';
import toast from 'react-hot-toast';
import { chatService, documentService, healthService } from '../services/api';
import { SEARCH_MODES, formatSearchMode } from '../utils/labels';

export default function AssistantPage() {
  const [sessions, setSessions] = useState([]);
  const [activeSessionId, setActiveSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [selectedDocIds, setSelectedDocIds] = useState([]);
  const [mode, setMode] = useState('document');
  const [strategy, setStrategy] = useState('hybrid_rerank');
  const [topK, setTopK] = useState(5);
  const [question, setQuestion] = useState('');
  const [asking, setAsking] = useState(false);
  const [aiAvailable, setAiAvailable] = useState(true);

  const loadSidebarData = async () => {
    try {
      const [hist, docs, deps] = await Promise.all([
        chatService.history(),
        documentService.list({ status: 'COMPLETED' }),
        healthService.getDependencies().catch(() => null),
      ]);
      setSessions(hist || []);
      setDocuments(docs.documents || []);
      if (deps?.dependencies?.ollama) {
        setAiAvailable(deps.dependencies.ollama.status === 'healthy');
      }
    } catch (err) {
      toast.error(err.message);
    }
  };

  useEffect(() => {
    loadSidebarData();
  }, []);

  const selectSession = async (id) => {
    setActiveSessionId(id);
    try {
      const detail = await chatService.getSession(id);
      setMessages(detail.messages || []);
    } catch (err) {
      toast.error(err.message);
    }
  };

  const handleNewChat = () => {
    setActiveSessionId(null);
    setMessages([]);
  };

  const handleDeleteSession = async (id, e) => {
    e.stopPropagation();
    try {
      await chatService.deleteSession(id);
      if (activeSessionId === id) handleNewChat();
      await loadSidebarData();
    } catch (err) {
      toast.error(err.message);
    }
  };

  const handleAsk = async (e) => {
    e.preventDefault();
    if (!question.trim() || asking) return;
    const q = question.trim();
    setQuestion('');
    setAsking(true);

    const tempUserMsg = { id: `tmp-u-${Date.now()}`, role: 'user', content: q };
    setMessages((prev) => [...prev, tempUserMsg]);

    try {
      const res = await chatService.ask({
        question: q,
        session_id: activeSessionId,
        mode,
        strategy,
        top_k: Number(topK),
        document_ids: mode === 'document' && selectedDocIds.length ? selectedDocIds : null,
      });
      setActiveSessionId(res.session_id);
      const assistantMsg = {
        id: res.message_id,
        role: 'assistant',
        content: res.answer,
        mode: res.mode || mode,
        evidence_sufficient: res.evidence_sufficient,
        citations: res.citations,
        claim_support: res.claim_support || [],
        retrieval_strategy: res.retrieval_strategy,
        latency_ms: res.total_latency_ms,
        model_used: res.model_used,
      };
      setMessages((prev) => [...prev, assistantMsg]);
      await loadSidebarData();
    } catch (err) {
      toast.error(err.message);
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          role: 'assistant',
          content: `Error: ${err.message}`,
          evidence_sufficient: false,
          citations: [],
        },
      ]);
    } finally {
      setAsking(false);
    }
  };

  const toggleDocFilter = (docId) => {
    setSelectedDocIds((prev) =>
      prev.includes(docId) ? prev.filter((id) => id !== docId) : [...prev, docId]
    );
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-6 h-[calc(100vh-8rem)]">
      {/* Left Sidebar: Sessions & Filters */}
      <div className="lg:col-span-1 flex flex-col gap-4 overflow-hidden">
        <button
          type="button"
          onClick={handleNewChat}
          className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700"
        >
          <Plus className="h-4 w-4" /> New Conversation
        </button>

        <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3">
          <div className="text-xs font-semibold uppercase text-slate-500">Assistant Mode</div>
          <div className="grid grid-cols-2 gap-1.5">
            <button
              type="button"
              onClick={() => setMode('document')}
              className={`px-2.5 py-1.5 rounded-lg text-xs font-medium border ${
                mode === 'document'
                  ? 'bg-indigo-600 text-white border-indigo-600'
                  : 'border-slate-300 dark:border-slate-700 text-slate-600 dark:text-slate-300'
              }`}
            >
              Documents
            </button>
            <button
              type="button"
              onClick={() => setMode('general')}
              className={`px-2.5 py-1.5 rounded-lg text-xs font-medium border ${
                mode === 'general'
                  ? 'bg-indigo-600 text-white border-indigo-600'
                  : 'border-slate-300 dark:border-slate-700 text-slate-600 dark:text-slate-300'
              }`}
            >
              General AI
            </button>
          </div>
          {mode === 'document' && (
            <>
              <div>
                <label className="text-xs text-slate-500 block mb-1">Search Mode</label>
                <select
                  value={strategy}
                  onChange={(e) => setStrategy(e.target.value)}
                  className="w-full px-2.5 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-xs"
                >
                  {SEARCH_MODES.map((s) => (
                    <option key={s.value} value={s.value}>
                      {s.label}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="text-xs text-slate-500 block mb-1">Sources to Review ({topK})</label>
                <input
                  type="range"
                  min="1"
                  max="15"
                  value={topK}
                  onChange={(e) => setTopK(e.target.value)}
                  className="w-full"
                />
              </div>
              <div>
                <div className="text-xs text-slate-500 mb-1">Filter Documents ({selectedDocIds.length || 'All'})</div>
                <div className="max-h-28 overflow-y-auto space-y-1">
                  {documents.map((d) => (
                    <label key={d.id} className="flex items-center gap-2 text-xs cursor-pointer">
                      <input
                        type="checkbox"
                        checked={selectedDocIds.includes(d.id)}
                        onChange={() => toggleDocFilter(d.id)}
                      />
                      <span className="truncate">{d.original_filename}</span>
                    </label>
                  ))}
                </div>
              </div>
            </>
          )}
        </div>

        <div className="flex-1 p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 overflow-y-auto space-y-2">
          <div className="text-xs font-semibold uppercase text-slate-500">Conversations</div>
          {sessions.length === 0 ? (
            <p className="text-xs text-slate-400">No saved conversations.</p>
          ) : (
            sessions.map((s) => (
              <div
                key={s.id}
                onClick={() => selectSession(s.id)}
                className={`p-2.5 rounded-lg cursor-pointer flex items-center justify-between gap-2 text-xs ${
                  activeSessionId === s.id
                    ? 'bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 font-medium'
                    : 'hover:bg-slate-100 dark:hover:bg-slate-800'
                }`}
              >
                <span className="truncate">{s.title}</span>
                <button
                  type="button"
                  onClick={(e) => handleDeleteSession(s.id, e)}
                  className="text-slate-400 hover:text-rose-600 shrink-0"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Main Chat Panel */}
      <div className="lg:col-span-3 flex flex-col rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 overflow-hidden">
        {!aiAvailable && (
          <div className="px-4 py-2.5 bg-amber-50 dark:bg-amber-950/50 border-b border-amber-200 dark:border-amber-800 text-amber-800 dark:text-amber-200 text-xs flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            <span>
              <strong>AI Assistant Notice:</strong> The AI assistant is temporarily unavailable. Please try again shortly.
            </span>
          </div>
        )}
        <div className="flex-1 p-5 overflow-y-auto space-y-4">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center text-slate-500 dark:text-slate-400">
              <ShieldCheck className="h-10 w-10 text-indigo-500 mb-3" />
              <h2 className="text-lg font-semibold text-slate-800 dark:text-slate-100">
                Evidence-Grounded AI Assistant
              </h2>
              <p className="text-sm max-w-md mt-1">
                Ask questions about your uploaded documents. Answers are strictly grounded in
                retrieved chunks with verified page and document citations.
              </p>
            </div>
          ) : (
            messages.map((m) => (
              <div
                key={m.id}
                className={`flex flex-col ${m.role === 'user' ? 'items-end' : 'items-start'}`}
              >
                <div
                  className={`max-w-3xl rounded-xl p-4 text-sm ${
                    m.role === 'user'
                      ? 'bg-indigo-600 text-white'
                      : 'bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700'
                  }`}
                >
                  <div className="whitespace-pre-wrap">{m.content}</div>

                  {m.role === 'assistant' && (
                    <div className="mt-3 pt-3 border-t border-slate-200 dark:border-slate-700 space-y-2">
                      <div className="flex flex-wrap items-center gap-2 text-xs">
                        {m.mode === 'general' || m.retrieval_strategy === 'general' ? (
                          <span className="inline-flex items-center gap-1 text-indigo-700 dark:text-indigo-300 font-medium">
                            General AI Response
                          </span>
                        ) : m.evidence_sufficient ? (
                          <span className="inline-flex items-center gap-1 text-emerald-700 dark:text-emerald-300 font-medium">
                            <ShieldCheck className="h-3.5 w-3.5" /> Evidence Grounded
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 text-amber-700 dark:text-amber-300 font-medium">
                            <AlertTriangle className="h-3.5 w-3.5" /> Insufficient Evidence
                          </span>
                        )}
                        {m.retrieval_strategy && m.retrieval_strategy !== 'general' && (
                          <span className="text-slate-400">· {formatSearchMode(m.retrieval_strategy)}</span>
                        )}
                        {m.latency_ms && (
                          <span className="text-slate-400">· {m.latency_ms} ms</span>
                        )}
                      </div>

                      {m.claim_support?.length > 0 && (
                        <div className="space-y-1.5">
                          <div className="text-xs font-semibold text-slate-500">
                            Statement Evidence Check
                          </div>
                          <div className="space-y-1">
                            {m.claim_support.map((cs, idx) => (
                              <div
                                key={idx}
                                className="flex items-start justify-between gap-2 text-xs p-2 rounded bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700"
                              >
                                <span className="text-slate-700 dark:text-slate-300">{cs.statement}</span>
                                <span
                                  className={`shrink-0 px-2 py-0.5 rounded-full font-medium ${
                                    cs.status === 'supported'
                                      ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                                      : cs.status === 'partially_supported'
                                      ? 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300'
                                      : 'bg-rose-100 text-rose-800 dark:bg-rose-950 dark:text-rose-300'
                                  }`}
                                >
                                  {cs.status.replace('_', ' ')}
                                </span>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {m.citations?.length > 0 && (
                        <div className="space-y-1.5">
                          <div className="text-xs font-semibold text-slate-500">
                            Verified Sources ({m.citations.length})
                          </div>
                          <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                            {m.citations.map((c, idx) => (
                              <div
                                key={`${c.chunk_id}-${idx}`}
                                className="p-2.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 text-xs space-y-1"
                              >
                                <div className="flex items-center justify-between font-medium">
                                  <span className="inline-flex items-center gap-1 truncate">
                                    <FileText className="h-3.5 w-3.5 text-indigo-500 shrink-0" />
                                    {c.document_name}
                                  </span>
                                  <span className="text-slate-400 shrink-0">
                                    {c.page_number ? `p.${c.page_number}` : 'doc-level'}
                                  </span>
                                </div>
                                <p className="text-slate-500 dark:text-slate-400 line-clamp-3">
                                  {c.source_text}
                                </p>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              </div>
            ))
          )}
          {asking && (
            <div className="flex items-center gap-2 text-sm text-slate-500">
              <Loader2 className="h-4 w-4 animate-spin" /> Retrieving evidence & generating grounded answer...
            </div>
          )}
        </div>

        <form
          onSubmit={handleAsk}
          className="p-4 border-t border-slate-200 dark:border-slate-800 flex gap-3"
        >
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder={
              mode === 'general'
                ? 'Ask a general question...'
                : 'Ask a question grounded in your documents...'
            }
            className="flex-1 px-4 py-2.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
          />
          <button
            type="submit"
            disabled={asking || !question.trim()}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700 disabled:opacity-50"
          >
            <Send className="h-4 w-4" /> Ask AI
          </button>
        </form>
      </div>
    </div>
  );
}
