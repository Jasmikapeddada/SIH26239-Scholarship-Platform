import { useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { Button, Callout, Input } from '../../components/ui';
import { AuthCard } from '../../features/auth/AuthCard';
import { useAuth } from '../../features/auth/auth-context';
import { EMPTY_FORM_ERRORS, formErrorsFrom, type FormErrorState } from '../../features/auth/formErrors';
import { PasswordField } from '../../features/auth/PasswordField';
import { textLinkClass } from '../../lib/linkStyles';

export interface LoginPageProps {
  portal: 'student' | 'officer';
}

export function LoginPage({ portal }: LoginPageProps) {
  const { login } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [errors, setErrors] = useState<FormErrorState>(EMPTY_FORM_ERRORS);

  const isStudent = portal === 'student';

  const onSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (submitting) return;
    setErrors(EMPTY_FORM_ERRORS);
    setSubmitting(true);
    try {
      await login({ email: email.trim(), password });
      // RedirectIfAuthenticated forwards to the role-appropriate portal once auth state updates.
    } catch (error) {
      setErrors(formErrorsFrom(error));
      setSubmitting(false);
    }
  };

  return (
    <AuthCard
      title={isStudent ? 'Student sign in' : 'Officer sign in'}
      description={
        isStudent
          ? 'Sign in to open your student portal.'
          : 'For institution, district, state, ministry, selection committee and administrator accounts.'
      }
      footer={
        isStudent ? (
          <p>
            New to the prototype?{' '}
            <Link to="/register" className={textLinkClass}>
              Create a student account
            </Link>
          </p>
        ) : (
          <p>Officer and administrator accounts are created by an administrator; there is no self-registration.</p>
        )
      }
    >
      <form onSubmit={onSubmit} noValidate className="flex flex-col gap-4">
        {errors.message && (
          <Callout tone="danger" title="Could not sign in">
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
        <PasswordField
          label="Password"
          name="password"
          autoComplete="current-password"
          required
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          error={errors.fields.password}
        />
        <div className="flex items-center justify-between gap-3 text-sm">
          <Link to="/forgot-password" className={textLinkClass}>
            Forgot password?
          </Link>
          <Link to="/login" className={textLinkClass}>
            Change portal
          </Link>
        </div>
        <Button type="submit" loading={submitting} className="w-full">
          Sign in
        </Button>
      </form>
    </AuthCard>
  );
}
