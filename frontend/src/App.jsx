import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import { ThemeProvider } from './context/ThemeContext';
import { AuthProvider } from './context/AuthContext';
import { ProtectedRoute, PublicOnlyRoute } from './components/ProtectedRoute';
import AppLayout from './layouts/AppLayout';
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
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
      <AuthProvider>
        <BrowserRouter>
          <Toaster position="top-right" />
          <Routes>
            <Route
              path="/login"
              element={
                <PublicOnlyRoute>
                  <LoginPage />
                </PublicOnlyRoute>
              }
            />
            <Route
              path="/register"
              element={
                <PublicOnlyRoute>
                  <RegisterPage />
                </PublicOnlyRoute>
              }
            />
            <Route
              path="/"
              element={
                <ProtectedRoute>
                  <AppLayout />
                </ProtectedRoute>
              }
            >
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
      </AuthProvider>
    </ThemeProvider>
  );
}
