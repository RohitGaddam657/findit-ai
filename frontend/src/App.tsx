import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { Navbar } from './components/Navbar';
import { LandingPage } from './pages/LandingPage';
import { AuthPage } from './pages/AuthPage';
import { UserDashboardPage } from './pages/UserDashboardPage';
import { ReportItemPage } from './pages/ReportItemPage';
import { MatchingDashboardPage } from './pages/MatchingDashboardPage';
import { OwnershipVerificationPage } from './pages/OwnershipVerificationPage';
import { NotificationsPage } from './pages/NotificationsPage';
import { RecoveryTrackingPage } from './pages/RecoveryTrackingPage';
import { AdminDashboardPage } from './pages/AdminDashboardPage';

const ProtectedRoute: React.FC<{ children: React.ReactNode; adminOnly?: boolean }> = ({
  children,
  adminOnly = false,
}) => {
  const { user, loading } = useAuth();
  if (loading) {
    return <div className="p-12 text-center text-slate-400 text-sm">Authenticating session...</div>;
  }
  if (!user) {
    return <Navigate to="/auth" replace />;
  }
  if (adminOnly && user.role !== 'admin') {
    return <Navigate to="/dashboard" replace />;
  }
  return <>{children}</>;
};

export const App: React.FC = () => {
  return (
    <AuthProvider>
      <BrowserRouter>
        <div className="min-h-screen flex flex-col">
          <Navbar />
          <main className="flex-1">
            <Routes>
              <Route path="/" element={<LandingPage />} />
              <Route path="/auth" element={<AuthPage />} />
              <Route path="/matches" element={<MatchingDashboardPage />} />
              <Route
                path="/dashboard"
                element={
                  <ProtectedRoute>
                    <UserDashboardPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/report/lost"
                element={
                  <ProtectedRoute>
                    <ReportItemPage mode="lost" />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/report/found"
                element={
                  <ProtectedRoute>
                    <ReportItemPage mode="found" />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/verification"
                element={
                  <ProtectedRoute>
                    <OwnershipVerificationPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/verification/:matchId"
                element={
                  <ProtectedRoute>
                    <OwnershipVerificationPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/notifications"
                element={
                  <ProtectedRoute>
                    <NotificationsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/recovery"
                element={
                  <ProtectedRoute>
                    <RecoveryTrackingPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/recovery/:matchId"
                element={
                  <ProtectedRoute>
                    <RecoveryTrackingPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin"
                element={
                  <ProtectedRoute adminOnly>
                    <AdminDashboardPage />
                  </ProtectedRoute>
                }
              />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </main>
          <footer className="border-t border-white/10 py-6 text-center text-xs text-slate-500">
            FindIt AI — Autonomous Multi-Agent Lost & Found Ecosystem • Privacy-Preserving & Role-Secured
          </footer>
        </div>
      </BrowserRouter>
    </AuthProvider>
  );
};

export default App;
