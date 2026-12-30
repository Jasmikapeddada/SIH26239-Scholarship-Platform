import { useState, type FormEvent } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { api } from '../../api/client';
import type { MessageResponse } from '../../api/types';
import { Button, Callout, Input } from '../../components/ui';
import { AuthCard } from '../../features/auth/AuthCard';
import { EMPTY_FORM_ERRORS, formErrorsFrom, type FormErrorState } from '../../features/auth/formErrors';
import { PasswordField } from '../../features/auth/PasswordField';
import { primaryLinkClass, textLinkClass } from '../../lib/linkStyles';

export function ResetPasswordPage() {
  const [searchParams] = useSearchParams();
  const [token, setToken] = useState(searchParams.get('token') ?? '');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [done, setDone] = useState<string | null>(null);
  const [errors, setErrors] = useState<FormErrorState>(EMPTY_FORM_ERRORS);

  const onSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (submitting) return;
    const clientFields: Record<string, string> = {};
    if (!token.trim()) clientFields.token = 'Reset token is required.';
    if (newPassword.length < 10) clientFields.new_password = 'Password must be at least 10 characters.';
    if (newPassword !== confirmPassword) clientFields.confirm_password = 'Passwords do not match.';
    if (Object.keys(clientFields).length > 0) {
      setErrors({ message: 'Please fix the highlighted fields.', fields: clientFields });
      return;
    }

    setErrors(EMPTY_FORM_ERRORS);
    setSubmitting(true);
    try {
      const response = await api.post<MessageResponse>(
        '/auth/reset-password',
        { token: token.trim(), new_password: newPassword },
        { skipAuthRefresh: true },
      );
      setDone(response.message);
    } catch (error) {
      setErrors(formErrorsFrom(error));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthCard
      title="Reset password"
      description="Use the single-use reset token issued for your account, then choose a new password."
      footer={
        <p>
          <Link to="/login" className={textLinkClass}>
            Back to sign in
          </Link>
        </p>
      }
    >
      {done ? (
        <div className="flex flex-col gap-4">
          <Callout tone="info" title="Password reset">
            {done}
          </Callout>
          <div>
            <Link to="/login" className={primaryLinkClass}>
              Go to sign in
            </Link>
          </div>
        </div>
      ) : (
        <form onSubmit={onSubmit} noValidate className="flex flex-col gap-4">
          {errors.message && (
            <Callout tone="danger" title="Could not reset password">
              {errors.message}
            </Callout>
          )}
          <Input
            label="Reset token"
            name="token"
            autoComplete="off"
            required
            value={token}
            onChange={(event) => setToken(event.target.value)}
            error={errors.fields.token}
          />
          <PasswordField
            label="New password"
            name="new_password"
            autoComplete="new-password"
            required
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
            Reset password
          </Button>
        </form>
      )}
    </AuthCard>
  );
}
