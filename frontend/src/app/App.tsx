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
import { AdminSchemeDetailPage } from '../pages/portal/AdminSchemeDetailPage';
import { AdminSchemeVersionPage } from '../pages/portal/AdminSchemeVersionPage';
import { AdminSchemesPage } from '../pages/portal/AdminSchemesPage';
import { AdminLayout } from '../pages/portal/AdminLayout';
import { OfficerPortal } from '../pages/portal/OfficerPortal';
import { StudentApplicationPage } from '../pages/portal/StudentApplicationPage';
import { StudentApplicationsPage } from '../pages/portal/StudentApplicationsPage';
import { StudentApplyPage } from '../pages/portal/StudentApplyPage';
import { StudentLayout } from '../pages/portal/StudentLayout';
import { StudentNotificationsPage } from '../pages/portal/StudentNotificationsPage';
import { StudentPortal } from '../pages/portal/StudentPortal';
import { StudentProfilePage } from '../pages/portal/StudentProfilePage';
import { StudentSchemeDetailPage } from '../pages/portal/StudentSchemeDetailPage';
import { StudentSchemesPage } from '../pages/portal/StudentSchemesPage';
import { SchemeCataloguePage } from '../pages/schemes/SchemeCataloguePage';
import { SchemeDetailPage } from '../pages/schemes/SchemeDetailPage';

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route element={<PublicLayout />}>
            <Route path="/" element={<HomePage />} />
            <Route path="/schemes" element={<SchemeCataloguePage />} />
            <Route path="/schemes/:code" element={<SchemeDetailPage />} />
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
                  <StudentLayout />
                </RequirePortal>
              </RequireAuth>
            }
          >
            <Route index element={<StudentPortal />} />
            <Route path="schemes" element={<StudentSchemesPage />} />
            <Route path="schemes/:code" element={<StudentSchemeDetailPage />} />
            <Route path="apply" element={<StudentApplyPage />} />
            <Route path="applications" element={<StudentApplicationsPage />} />
            <Route path="applications/:id" element={<StudentApplicationPage />} />
            <Route path="profile" element={<StudentProfilePage />} />
            <Route path="notifications" element={<StudentNotificationsPage />} />
          </Route>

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
                  <AdminLayout />
                </RequirePortal>
              </RequireAuth>
            }
          >
            <Route index element={<AdminPortal />} />
            <Route path="schemes" element={<AdminSchemesPage />} />
            <Route path="schemes/:schemeId" element={<AdminSchemeDetailPage />} />
            <Route path="schemes/:schemeId/versions/:versionId" element={<AdminSchemeVersionPage />} />
          </Route>
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
