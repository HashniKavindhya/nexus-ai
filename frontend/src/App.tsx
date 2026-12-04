import { Navigate, Route, Routes } from 'react-router-dom';

import SessionProvider from './auth/SessionProvider';
import { useSession } from './auth/session';
import AppLayout from './layouts/AppLayout';
import AnalyticsPage from './pages/AnalyticsPage';
import AuthPage from './pages/AuthPage';
import DocumentsPage from './pages/DocumentsPage';
import SettingsPage from './pages/SettingsPage';
import WorkspacePage from './pages/WorkspacePage';

function ProtectedLayout() {
  const { user } = useSession();
  return user ? <AppLayout key={user.id} /> : <Navigate to="/login" replace />;
}

export default function App() {
  return (
    <SessionProvider>
      <Routes>
        <Route path="login" element={<AuthPage key="login" />} />
        <Route path="register" element={<AuthPage key="register" registration />} />
        <Route element={<ProtectedLayout />}>
          <Route index element={<WorkspacePage />} />
          <Route path="documents" element={<DocumentsPage />} />
          <Route path="analytics" element={<AnalyticsPage />} />
          <Route path="settings" element={<SettingsPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </SessionProvider>
  );
}
