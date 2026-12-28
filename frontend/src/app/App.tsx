import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { PublicLayout } from '../components/layout/PublicLayout';
import { AuthProvider } from '../features/auth/AuthProvider';
import { RedirectIfAuthenticated, RequireAuth, RequirePortal } from '../features/auth/guards';
import { ChangePasswordPage } from '../pages/auth/ChangePasswordPage';
import { ForbiddenPage } from '../pages/auth/ForbiddenPage';
import { ForgotPasswordPage } from '../pages/auth/ForgotPasswordPage';
import { LoginPage } from '../pages/auth/LoginPage';
import { LoginRolePage } from '../pages/auth/LoginRolePage';
import { RegisterPage } from '../pages/auth/RegisterPage';
import { ResetPasswordPage } from '../pages/auth/ResetPasswordPage';
import { HomePage } from '../pages/HomePage';
import { NotFoundPage } from '../pages/NotFoundPage';
import { AdminPortal } from '../pages/portal/AdminPortal';
import { OfficerPortal } from '../pages/portal/OfficerPortal';
import { StudentPortal } from '../pages/portal/StudentPortal';

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route element={<PublicLayout />}>
            <Route path="/" element={<HomePage />} />
            <Route path="/login" element={<LoginRolePage />} />
            <Route
              path="/login/student"
              element={
                <RedirectIfAuthenticated>
                  <LoginPage portal="student" />
                </RedirectIfAuthenticated>
              }
            />
            <Route
              path="/login/officer"
              element={
                <RedirectIfAuthenticated>
                  <LoginPage portal="officer" />
                </RedirectIfAuthenticated>
              }
            />
            <Route
              path="/register"
              element={
                <RedirectIfAuthenticated>
                  <RegisterPage />
                </RedirectIfAuthenticated>
              }
            />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />
            <Route path="/reset-password" element={<ResetPasswordPage />} />
            <Route path="/forbidden" element={<ForbiddenPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Route>

          <Route element={<RequireAuth><PublicLayout /></RequireAuth>}>
            <Route path="/change-password" element={<ChangePasswordPage />} />
          </Route>

          <Route
            path="/student"
            element={
              <RequireAuth>
                <RequirePortal portal="student">
                  <StudentPortal />
                </RequirePortal>
              </RequireAuth>
            }
          />
          <Route
            path="/officer"
            element={
              <RequireAuth>
                <RequirePortal portal="officer">
                  <OfficerPortal />
                </RequirePortal>
              </RequireAuth>
            }
          />
          <Route
            path="/admin"
            element={
              <RequireAuth>
                <RequirePortal portal="admin">
                  <AdminPortal />
                </RequirePortal>
              </RequireAuth>
            }
          />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
