import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Button, Callout } from '../../components/ui';
import { AuthCard } from '../../features/auth/AuthCard';
import { useAuth } from '../../features/auth/auth-context';
import { EMPTY_FORM_ERRORS, formErrorsFrom, type FormErrorState } from '../../features/auth/formErrors';
import { PasswordField } from '../../features/auth/PasswordField';
import { PORTAL_HOME, portalForRoles, postAuthTarget } from '../../features/auth/roles';
import { textLinkClass } from '../../lib/linkStyles';

export function ChangePasswordPage() {
  const { user, changePassword } = useAuth();
  const navigate = useNavigate();
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [errors, setErrors] = useState<FormErrorState>(EMPTY_FORM_ERRORS);

  const forced = user?.must_change_password ?? false;
  const portal = portalForRoles(user?.roles);
  const portalHome = portal ? PORTAL_HOME[portal] : null;

  const onSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (submitting) return;
    const clientFields: Record<string, string> = {};
    if (!currentPassword) clientFields.current_password = 'Current password is required.';
    if (newPassword.length < 10) clientFields.new_password = 'Password must be at least 10 characters.';
    if (newPassword !== confirmPassword) clientFields.confirm_password = 'Passwords do not match.';
    if (Object.keys(clientFields).length > 0) {
      setErrors({ message: 'Please fix the highlighted fields.', fields: clientFields });
      return;
    }

    setErrors(EMPTY_FORM_ERRORS);
    setSubmitting(true);
    try {
      const me = await changePassword({
        current_password: currentPassword,
        new_password: newPassword,
      });
      navigate(postAuthTarget(me, null), { replace: true });
    } catch (error) {
      setErrors(formErrorsFrom(error));
      setSubmitting(false);
    }
  };

  return (
    <AuthCard
      title="Change password"
      description={
        forced
          ? 'Your account must set a new password before you can continue.'
          : 'Choose a new password for your account. Other sessions are signed out after the change.'
      }
      footer={
        forced ? (
          <p>You will return to your portal once the new password is saved.</p>
        ) : portalHome ? (
          <p>
            <Link to={portalHome} className={textLinkClass}>
              Back to your portal
            </Link>
          </p>
        ) : undefined
      }
    >
      <form onSubmit={onSubmit} noValidate className="flex flex-col gap-4">
        {forced && (
          <Callout tone="warning" title="Password change required">
            An administrator has asked you to replace your temporary password.
          </Callout>
        )}
        {errors.message && (
          <Callout tone="danger" title="Could not change password">
            {errors.message}
          </Callout>
        )}
        <PasswordField
          label="Current password"
          name="current_password"
          autoComplete="current-password"
          required
          value={currentPassword}
          onChange={(event) => setCurrentPassword(event.target.value)}
          error={errors.fields.current_password}
        />
        <PasswordField
          label="New password"
          name="new_password"
          autoComplete="new-password"
          required
          hint="At least 10 characters, with upper and lower case letters, a digit or a symbol."
          value={newPassword}
          onChange={(event) => setNewPassword(event.target.value)}
          error={errors.fields.new_password}
        />
        <PasswordField
          label="Confirm new password"
          name="confirm_password"
          autoComplete="new-password"
          required
          value={confirmPassword}
          onChange={(event) => setConfirmPassword(event.target.value)}
          error={errors.fields.confirm_password}
        />
        <Button type="submit" loading={submitting} className="w-full">
          Update password
        </Button>
      </form>
    </AuthCard>
  );
}
