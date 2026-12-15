import { BrowserRouter, Route, Routes } from 'react-router-dom';

import AppShell from './components/AppShell';
import { AuthProvider } from './components/AuthContext';
import ErrorBoundary from './components/ErrorBoundary';
import ProtectedRoute from './components/ProtectedRoute';
import RequireCapability from './components/RequireCapability';
import LoginPage from './pages/Login';
import { ForbiddenPage, NotFoundPage, UnauthorizedPage } from './pages/errors/ErrorPages';
import ImportFileList from './pages/imports/ImportFileList';
import ImportPreview from './pages/imports/ImportPreview';
import HomeRoute from './pages/HomeRoute';
import ManagementDashboardsPage from './pages/dashboard/ManagementDashboardsPage';
import UsersPage from './pages/accounts/UsersPage';
import QcEvaluationsPage from './pages/qc/QcEvaluationsPage';
import ReportsPage from './pages/reports/ReportsPage';
import CaseView from './pages/samples/CaseView';
import SampleDetail from './pages/samples/SampleDetail';
import SampleList from './pages/samples/SampleList';
import RunReviewPage from './pages/review/RunReviewPage';
import RulesPage from './pages/settings/RulesPage';

/**
 * Route map of the SPA (011 US1/US2).
 *
 * Everything except `/login` sits behind the session gate; each section additionally
 * checks the capability that the server already enforces on its own API.
 */
export default function App() {
  return (
    <ErrorBoundary>
      <BrowserRouter>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<LoginPage />} />

            <Route element={<ProtectedRoute />}>
              <Route element={<AppShell />}>
                <Route path="/" element={<HomeRoute />} />
                <Route path="/imports" element={<ImportFileList />} />
                <Route path="/imports/:id" element={<ImportPreview />} />
                <Route
                  path="/review"
                  element={
                    <RequireCapability capability="import.view">
                      <RunReviewPage />
                    </RequireCapability>
                  }
                />
                <Route
                  path="/qc"
                  element={
                    <RequireCapability capability="import.view">
                      <QcEvaluationsPage />
                    </RequireCapability>
                  }
                />
                <Route
                  path="/samples"
                  element={
                    <RequireCapability capability="samples.view">
                      <SampleList />
                    </RequireCapability>
                  }
                />
                <Route
                  path="/samples/:id"
                  element={
                    <RequireCapability capability="samples.view">
                      <SampleDetail />
                    </RequireCapability>
                  }
                />
                <Route
                  path="/cases/:id"
                  element={
                    <RequireCapability capability="samples.view">
                      <CaseView />
                    </RequireCapability>
                  }
                />
                <Route
                  path="/dashboards"
                  element={
                    <RequireCapability capability="results.approve">
                      <ManagementDashboardsPage />
                    </RequireCapability>
                  }
                />
                <Route
                  path="/accounts"
                  element={
                    <RequireCapability capability="accounts.manage">
                      <UsersPage />
                    </RequireCapability>
                  }
                />
                <Route
                  path="/reports"
                  element={
                    <RequireCapability capability="import.view">
                      <ReportsPage />
                    </RequireCapability>
                  }
                />
                <Route
                  path="/rules"
                  element={
                    <RequireCapability capability="import.view">
                      <RulesPage />
                    </RequireCapability>
                  }
                />
                <Route path="/401" element={<UnauthorizedPage />} />
                <Route path="/403" element={<ForbiddenPage />} />
                <Route path="*" element={<NotFoundPage />} />
              </Route>
            </Route>
          </Routes>
        </AuthProvider>
      </BrowserRouter>
    </ErrorBoundary>
  );
}
