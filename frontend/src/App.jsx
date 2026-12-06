import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import { ThemeProvider } from './context/ThemeContext';
import AppLayout from './layouts/AppLayout';
import OverviewPage from './pages/OverviewPage';
import DocumentsPage from './pages/DocumentsPage';
import AssistantPage from './pages/AssistantPage';
import RetrievalPlaygroundPage from './pages/RetrievalPlaygroundPage';
import EvaluationCenterPage from './pages/EvaluationCenterPage';
import BenchmarkLabPage from './pages/BenchmarkLabPage';
import DatasetManagerPage from './pages/DatasetManagerPage';
import SystemMonitorPage from './pages/SystemMonitorPage';
import SettingsPage from './pages/SettingsPage';

export default function App() {
  return (
    <ThemeProvider>
      <BrowserRouter>
        <Toaster position="top-right" />
        <Routes>
          <Route path="/" element={<AppLayout />}>
            <Route index element={<OverviewPage />} />
            <Route path="documents" element={<DocumentsPage />} />
            <Route path="assistant" element={<AssistantPage />} />
            <Route path="retrieval" element={<RetrievalPlaygroundPage />} />
            <Route path="evaluation" element={<EvaluationCenterPage />} />
            <Route path="benchmark" element={<BenchmarkLabPage />} />
            <Route path="datasets" element={<DatasetManagerPage />} />
            <Route path="monitor" element={<SystemMonitorPage />} />
            <Route path="settings" element={<SettingsPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </ThemeProvider>
  );
}
