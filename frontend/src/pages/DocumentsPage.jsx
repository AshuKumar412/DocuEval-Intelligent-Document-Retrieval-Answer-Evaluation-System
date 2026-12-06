import { useEffect, useRef, useState } from 'react';
import {
  Upload,
  Search,
  Trash2,
  RefreshCw,
  Eye,
  RotateCcw,
  FileText,
  X,
  AlertCircle,
} from 'lucide-react';
import toast from 'react-hot-toast';
import { documentService } from '../services/api';
import StatusBadge from '../components/StatusBadge';

const PROCESSING_STATUSES = new Set([
  'UPLOADED',
  'VALIDATING',
  'EXTRACTING',
  'CHUNKING',
  'EMBEDDING',
  'INDEXING',
]);

function formatBytes(bytes) {
  if (!bytes) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export default function DocumentsPage() {
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [dragActive, setDragActive] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(null);
  const [previewDoc, setPreviewDoc] = useState(null);
  const [previewStrategy, setPreviewStrategy] = useState('simple');
  const [errorDetailDoc, setErrorDetailDoc] = useState(null);
  const fileInputRef = useRef(null);

  const loadDocuments = async () => {
    try {
      const params = {};
      if (search.trim()) params.search = search.trim();
      if (statusFilter) params.status = statusFilter;
      if (typeFilter) params.file_type = typeFilter;
      const data = await documentService.list(params);
      setDocuments(data.documents || []);
    } catch (err) {
      toast.error(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDocuments();
  }, [search, statusFilter, typeFilter]);

  // Poll while any document is actively processing
  useEffect(() => {
    const hasProcessing = documents.some((d) => PROCESSING_STATUSES.has(d.status));
    if (!hasProcessing) return;
    const timer = setInterval(loadDocuments, 2000);
    return () => clearInterval(timer);
  }, [documents]);

  const handleFiles = async (fileList) => {
    const files = Array.from(fileList || []);
    if (!files.length) return;
    setUploadProgress(0);
    try {
      if (files.length === 1) {
        await documentService.upload(files[0], (evt) => {
          if (evt.total) setUploadProgress(Math.round((evt.loaded * 100) / evt.total));
        });
        toast.success(`Uploaded ${files[0].name}`);
      } else {
        const res = await documentService.uploadBatch(files, (evt) => {
          if (evt.total) setUploadProgress(Math.round((evt.loaded * 100) / evt.total));
        });
        toast.success(`Accepted ${res.accepted_count} file(s); ${res.failed_count} skipped/failed`);
      }
      await loadDocuments();
    } catch (err) {
      toast.error(err.message);
    } finally {
      setUploadProgress(null);
    }
  };

  const handleDelete = async (doc) => {
    try {
      await documentService.delete(doc.id);
      toast.success(`Deleted ${doc.original_filename}`);
      await loadDocuments();
    } catch (err) {
      toast.error(err.message);
    }
  };

  const handleReprocess = async (doc) => {
    try {
      await documentService.reprocess(doc.id);
      toast.success(`Reprocessing ${doc.original_filename}`);
      await loadDocuments();
    } catch (err) {
      toast.error(err.message);
    }
  };

  const openPreview = async (doc, strategy = 'simple') => {
    try {
      setPreviewStrategy(strategy);
      const data = await documentService.preview(doc.id, strategy);
      setPreviewDoc(data);
    } catch (err) {
      toast.error(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Document Management</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Upload PDF, DOCX, and TXT files for extraction, dual chunking, and vector indexing.
          </p>
        </div>
        <button
          type="button"
          onClick={loadDocuments}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg border border-slate-300 dark:border-slate-700 text-sm font-medium hover:bg-slate-100 dark:hover:bg-slate-800"
        >
          <RefreshCw className="h-4 w-4" /> Refresh
        </button>
      </div>

      {/* Dropzone */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragActive(true);
        }}
        onDragLeave={() => setDragActive(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragActive(false);
          handleFiles(e.dataTransfer.files);
        }}
        onClick={() => fileInputRef.current?.click()}
        className={`cursor-pointer rounded-xl border-2 border-dashed p-8 text-center transition-colors ${
          dragActive
            ? 'border-indigo-500 bg-indigo-50/70 dark:bg-indigo-950/30'
            : 'border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 hover:border-indigo-400'
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".pdf,.docx,.txt"
          className="hidden"
          onChange={(e) => handleFiles(e.target.files)}
        />
        <Upload className="h-8 w-8 mx-auto text-indigo-600 dark:text-indigo-400 mb-2" />
        <p className="text-sm font-medium">
          Drag & drop documents here, or <span className="text-indigo-600">browse files</span>
        </p>
        <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
          Supports PDF, DOCX, and TXT (SHA-256 duplicate detection enabled)
        </p>
        {uploadProgress !== null && (
          <div className="mt-4 max-w-xs mx-auto">
            <div className="h-2 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
              <div
                className="h-full bg-indigo-600 transition-all"
                style={{ width: `${uploadProgress}%` }}
              />
            </div>
            <span className="text-xs text-slate-500 mt-1 block">Uploading {uploadProgress}%</span>
          </div>
        )}
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-3 items-center">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="h-4 w-4 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search documents by filename..."
            className="w-full pl-9 pr-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
        >
          <option value="">All Statuses</option>
          <option value="COMPLETED">Completed</option>
          <option value="FAILED">Failed</option>
          <option value="UPLOADED">Uploaded</option>
        </select>
        <select
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
        >
          <option value="">All Types</option>
          <option value="pdf">PDF</option>
          <option value="docx">DOCX</option>
          <option value="txt">TXT</option>
        </select>
      </div>

      {/* Documents Table */}
      <div className="rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm overflow-x-auto">
        {loading ? (
          <div className="p-8 text-center text-sm text-slate-500">Loading documents...</div>
        ) : documents.length === 0 ? (
          <div className="p-12 text-center text-sm text-slate-500 dark:text-slate-400">
            <FileText className="h-8 w-8 mx-auto mb-2 text-slate-400" />
            No documents found. Upload a PDF, DOCX, or TXT file to get started.
          </div>
        ) : (
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 dark:bg-slate-800/60 text-xs uppercase text-slate-500 dark:text-slate-400">
              <tr>
                <th className="px-4 py-3">Document</th>
                <th className="px-4 py-3">Type</th>
                <th className="px-4 py-3">Size</th>
                <th className="px-4 py-3">Pages</th>
                <th className="px-4 py-3">Chunks</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Uploaded</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {documents.map((doc) => (
                <tr key={doc.id} className="hover:bg-slate-50/60 dark:hover:bg-slate-800/30">
                  <td className="px-4 py-3 font-medium max-w-xs truncate">{doc.original_filename}</td>
                  <td className="px-4 py-3 uppercase text-xs">{doc.file_type}</td>
                  <td className="px-4 py-3">{formatBytes(doc.file_size)}</td>
                  <td className="px-4 py-3">{doc.page_count ?? 'N/A'}</td>
                  <td className="px-4 py-3">
                    {doc.chunk_count}{' '}
                    <span className="text-xs text-slate-400">
                      ({doc.simple_chunk_count}S / {doc.semantic_chunk_count}M)
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-1.5">
                      <StatusBadge status={doc.status} />
                      {doc.error_message && (
                        <button
                          type="button"
                          onClick={() => setErrorDetailDoc(doc)}
                          className="text-rose-600 hover:text-rose-700"
                          title="Inspect error"
                        >
                          <AlertCircle className="h-4 w-4" />
                        </button>
                      )}
                    </div>
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-500">
                    {new Date(doc.uploaded_at).toLocaleString()}
                  </td>
                  <td className="px-4 py-3 text-right">
                    <div className="inline-flex items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => openPreview(doc)}
                        className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300"
                        title="Preview chunks"
                      >
                        <Eye className="h-4 w-4" />
                      </button>
                      <button
                        type="button"
                        onClick={() => handleReprocess(doc)}
                        className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-indigo-600"
                        title="Reprocess document"
                      >
                        <RotateCcw className="h-4 w-4" />
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDelete(doc)}
                        className="p-1.5 rounded-lg hover:bg-rose-50 dark:hover:bg-rose-950/40 text-rose-600"
                        title="Delete document and vectors"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Preview Modal */}
      {previewDoc && (
        <div className="fixed inset-0 z-50 bg-slate-900/60 flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 max-w-3xl w-full max-h-[85vh] flex flex-col shadow-xl">
            <div className="p-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
              <div>
                <h3 className="font-semibold text-base">{previewDoc.filename}</h3>
                <p className="text-xs text-slate-500">
                  {previewDoc.total_chunks} chunks ({previewStrategy})
                </p>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => openPreview({ id: previewDoc.id }, 'simple')}
                  className={`px-2.5 py-1 rounded text-xs font-medium ${
                    previewStrategy === 'simple'
                      ? 'bg-indigo-600 text-white'
                      : 'bg-slate-100 dark:bg-slate-800'
                  }`}
                >
                  Simple
                </button>
                <button
                  type="button"
                  onClick={() => openPreview({ id: previewDoc.id }, 'semantic')}
                  className={`px-2.5 py-1 rounded text-xs font-medium ${
                    previewStrategy === 'semantic'
                      ? 'bg-indigo-600 text-white'
                      : 'bg-slate-100 dark:bg-slate-800'
                  }`}
                >
                  Semantic
                </button>
                <button
                  type="button"
                  onClick={() => setPreviewDoc(null)}
                  className="p-1 text-slate-400 hover:text-slate-600"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>
            </div>
            <div className="p-4 overflow-y-auto space-y-3">
              {previewDoc.chunks.length === 0 ? (
                <p className="text-sm text-slate-500">No chunks available for this strategy.</p>
              ) : (
                previewDoc.chunks.map((c) => (
                  <div
                    key={c.id}
                    className="p-3.5 rounded-lg bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700 text-sm space-y-1.5"
                  >
                    <div className="flex items-center justify-between text-xs text-slate-500">
                      <span>
                        Chunk #{c.chunk_index} · Page: {c.page_range || 'unavailable'}
                      </span>
                      <span>{c.char_count} chars</span>
                    </div>
                    <p className="whitespace-pre-wrap text-slate-700 dark:text-slate-200">{c.text}</p>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {/* Error Detail Modal */}
      {errorDetailDoc && (
        <div className="fixed inset-0 z-50 bg-slate-900/60 flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 max-w-lg w-full p-5 space-y-3 shadow-xl">
            <div className="flex items-center justify-between">
              <h3 className="font-semibold text-rose-600">Processing Error</h3>
              <button type="button" onClick={() => setErrorDetailDoc(null)}>
                <X className="h-5 w-5" />
              </button>
            </div>
            <p className="text-sm font-medium">{errorDetailDoc.original_filename}</p>
            <div className="p-3 rounded-lg bg-rose-50 dark:bg-rose-950/40 text-xs text-rose-800 dark:text-rose-200">
              {errorDetailDoc.error_message}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
