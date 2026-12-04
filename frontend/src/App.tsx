
import {
  Routes,
  Route,
  Navigate,
} from 'react-router-dom';

import AppLayout from './layouts/AppLayout';

import WorkspacePage from './pages/WorkspacePage';
import DocumentsPage from './pages/DocumentsPage';
import SettingsPage from './pages/SettingsPage';
import AnalyticsPage from './pages/AnalyticsPage';

export default function App() {

  return (

    <Routes>

      <Route element={<AppLayout />}>

        <Route
          index
          element={<WorkspacePage />}
        />

        <Route
          path="documents"
          element={<DocumentsPage />}
        />

        <Route
          path="settings"
          element={<SettingsPage />}
        />

        <Route
          path="*"
          element={<Navigate to="/" replace />}
        />

        <Route
          path="analytics"
          element={<AnalyticsPage />}
        />

      </Route>

    </Routes>

  );
}
