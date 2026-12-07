import axios from 'axios';
import { formatUserError } from '../utils/errors';

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ||
  (import.meta.env.DEV ? 'http://localhost:8000/api/v1' : '/api/v1');

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 180000,
  withCredentials: true,
});

// In-memory access token fallback (never stored in localStorage)
let inMemoryToken = null;
export const setInMemoryToken = (token) => {
  inMemoryToken = token || null;
};

api.interceptors.request.use((config) => {
  if (inMemoryToken) {
    config.headers.Authorization = `Bearer ${inMemoryToken}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      inMemoryToken = null;
    }
    return Promise.reject(new Error(formatUserError(error)));
  }
);

export const authService = {
  register: (payload) => api.post('/auth/register', payload).then((r) => r.data),
  login: (payload) => api.post('/auth/login', payload).then((r) => r.data),
  me: () => api.get('/auth/me').then((r) => r.data),
  logout: () => api.post('/auth/logout').then((r) => r.data),
};

export const healthService = {
  getHealth: () => api.get('/health').then((r) => r.data),
  getDependencies: () => api.get('/health/dependencies').then((r) => r.data),
};

export const monitorService = {
  getOverview: () => api.get('/monitor/overview').then((r) => r.data),
  getIntegrity: () => api.get('/monitor/integrity').then((r) => r.data),
};

export const documentService = {
  list: (params = {}) => api.get('/documents', { params }).then((r) => r.data),
  get: (id) => api.get(`/documents/${id}`).then((r) => r.data),
  getStatus: (id) => api.get(`/documents/${id}/status`).then((r) => r.data),
  preview: (id, strategy = 'simple') =>
    api.get(`/documents/${id}/preview`, { params: { strategy } }).then((r) => r.data),
  upload: (file, onUploadProgress) => {
    const form = new FormData();
    form.append('file', file);
    return api
      .post('/documents/upload', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress,
      })
      .then((r) => r.data);
  },
  uploadBatch: (files, onUploadProgress) => {
    const form = new FormData();
    files.forEach((f) => form.append('files', f));
    return api
      .post('/documents/upload/batch', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress,
      })
      .then((r) => r.data);
  },
  delete: (id) => api.delete(`/documents/${id}`).then((r) => r.data),
  reprocess: (id) => api.post(`/documents/${id}/reprocess`).then((r) => r.data),
};

export const retrievalService = {
  search: (payload) => api.post('/retrieval/search', payload).then((r) => r.data),
  compare: (payload) => api.post('/retrieval/compare', payload).then((r) => r.data),
};

export const chatService = {
  ask: (payload) => api.post('/chat/ask', payload).then((r) => r.data),
  history: () => api.get('/chat/history').then((r) => r.data),
  getSession: (sessionId) => api.get(`/chat/${sessionId}`).then((r) => r.data),
  deleteSession: (sessionId) => api.delete(`/chat/${sessionId}`).then((r) => r.data),
};

export const evaluationService = {
  listDatasets: () => api.get('/evaluation/datasets').then((r) => r.data),
  createDataset: (payload) => api.post('/evaluation/datasets', payload).then((r) => r.data),
  importDataset: (name, description, file) => {
    const form = new FormData();
    form.append('name', name);
    form.append('description', description || '');
    form.append('file', file);
    return api
      .post('/evaluation/datasets/import', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      .then((r) => r.data);
  },
  getDataset: (id) => api.get(`/evaluation/datasets/${id}`).then((r) => r.data),
  updateDataset: (id, payload) =>
    api.put(`/evaluation/datasets/${id}`, payload).then((r) => r.data),
  deleteDataset: (id) => api.delete(`/evaluation/datasets/${id}`).then((r) => r.data),
  run: (payload) => api.post('/evaluation/run', payload).then((r) => r.data),
  listRuns: () => api.get('/evaluation/runs').then((r) => r.data),
  getRun: (runId) => api.get(`/evaluation/runs/${runId}`).then((r) => r.data),
  getRunResults: (runId) =>
    api.get(`/evaluation/runs/${runId}/results`).then((r) => r.data),
  getEnterpriseSummary: () =>
    api.get('/evaluation/enterprise-summary').then((r) => r.data),
};

export const benchmarkService = {
  run: (payload) => api.post('/benchmark/run', payload).then((r) => r.data),
  listResults: () => api.get('/benchmark/results').then((r) => r.data),
  compare: (runId) =>
    api.get('/benchmark/compare', { params: runId ? { run_id: runId } : {} }).then((r) => r.data),
};

export const reportService = {
  evaluationUrl: (runId, format = 'json') =>
    `${API_BASE_URL}/reports/evaluation/${runId}?format=${format}`,
  benchmarkUrl: (runId, format = 'json') =>
    `${API_BASE_URL}/reports/benchmark/${runId}?format=${format}`,
};

export const settingsService = {
  get: () => api.get('/settings').then((r) => r.data),
  update: (payload) => api.put('/settings', payload).then((r) => r.data),
};

export default api;
