import { useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../../api/client';
import type { ForgotPasswordResponse } from '../../api/types';
import { Button, Callout, Input } from '../../components/ui';
import { AuthCard } from '../../features/auth/AuthCard';
import { EMPTY_FORM_ERRORS, formErrorsFrom, type FormErrorState } from '../../features/auth/formErrors';
import { primaryLinkClass, textLinkClass } from '../../lib/linkStyles';

interface RequestResult {
  message: string;
  devToken?: string;
}

export function ForgotPasswordPage() {
  const [email, setEmail] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<RequestResult | null>(null);
  const [errors, setErrors] = useState<FormErrorState>(EMPTY_FORM_ERRORS);

  const onSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (submitting) return;
    setErrors(EMPTY_FORM_ERRORS);
    setSubmitting(true);
    try {
      const response = await api.post<ForgotPasswordResponse>(
        '/auth/forgot-password',
        { email: email.trim() },
        { skipAuthRefresh: true },
      );
      setResult({ message: response.message, devToken: response.dev_token });
    } catch (error) {
      setErrors(formErrorsFrom(error));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthCard
      title="Forgot password"
      description="Enter your account email. If an account exists for that address, password reset instructions are issued."
      footer={
        <p>
          Remembered your password?{' '}
          <Link to="/login" className={textLinkClass}>
            Back to sign in
          </Link>
        </p>
      }
    >
      {result ? (
        <div className="flex flex-col gap-4">
          <Callout tone="info" title="Check your email">
            {result.message}
          </Callout>
          {result.devToken && (
            <Callout tone="warning" title="Development-only reset link">
              <p>
                The API is running in development mode, so the reset token is returned here for local
                testing. Production responses never include it.
              </p>
              <p className="mt-2 break-all font-mono text-xs">{result.devToken}</p>
              <div className="mt-3">
                <Link
                  to={`/reset-password?token=${encodeURIComponent(result.devToken)}`}
                  className={primaryLinkClass}
                >
                  Continue to reset password
                </Link>
              </div>
            </Callout>
          )}
          <p className="text-sm text-ink-700">
            In this prototype no real email is sent. If you are running in development mode, use the
            development link shown above; otherwise use the reset token provided by your local setup.
          </p>
        </div>
      ) : (
        <form onSubmit={onSubmit} noValidate className="flex flex-col gap-4">
          {errors.message && (
            <Callout tone="danger" title="Could not request a reset">
              {errors.message}
            </Callout>
          )}
          <Input
            label="Email"
            name="email"
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            error={errors.fields.email}
          />
          <Button type="submit" loading={submitting} className="w-full">
            Send reset instructions
          </Button>
        </form>
      )}
    </AuthCard>
  );
}
