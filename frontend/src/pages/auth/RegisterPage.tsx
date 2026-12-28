import { useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { Button, Callout, Input } from '../../components/ui';
import { AuthCard } from '../../features/auth/AuthCard';
import { useAuth } from '../../features/auth/auth-context';
import { EMPTY_FORM_ERRORS, formErrorsFrom, type FormErrorState } from '../../features/auth/formErrors';
import { PasswordField } from '../../features/auth/PasswordField';
import { textLinkClass } from '../../lib/linkStyles';

export function RegisterPage() {
  const { register } = useAuth();
  const [email, setEmail] = useState('');
  const [fullName, setFullName] = useState('');
  const [mobile, setMobile] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [errors, setErrors] = useState<FormErrorState>(EMPTY_FORM_ERRORS);

  const onSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (submitting) return;
    const clientFields: Record<string, string> = {};
    if (!email.trim()) clientFields.email = 'Email is required.';
    if (!fullName.trim()) clientFields.full_name = 'Full name is required.';
    if (password.length < 10) clientFields.password = 'Password must be at least 10 characters.';
    if (password !== confirmPassword) clientFields.confirm_password = 'Passwords do not match.';
    if (Object.keys(clientFields).length > 0) {
      setErrors({ message: 'Please fix the highlighted fields.', fields: clientFields });
      return;
    }

    setErrors(EMPTY_FORM_ERRORS);
    setSubmitting(true);
    try {
      await register({
        email: email.trim(),
        full_name: fullName.trim(),
        password,
        mobile: mobile.trim() || undefined,
      });
      // RedirectIfAuthenticated forwards to the student portal once auth state updates.
    } catch (error) {
      setErrors(formErrorsFrom(error));
      setSubmitting(false);
    }
  };

  return (
    <AuthCard
      title="Create a student account"
      description="Register to open your student portal. This prototype stores synthetic, fictional data only."
      footer={
        <p>
          Already registered?{' '}
          <Link to="/login/student" className={textLinkClass}>
            Sign in
          </Link>
        </p>
      }
    >
      <form onSubmit={onSubmit} noValidate className="flex flex-col gap-4">
        <Callout tone="prototype" title="Synthetic data only">
          Use fictional details. Do not enter real Aadhaar numbers, bank account details, OTPs or other
          personal identity data.
        </Callout>
        {errors.message && (
          <Callout tone="danger" title="Could not create account">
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
        <Input
          label="Full name"
          name="full_name"
          autoComplete="name"
          required
          value={fullName}
          onChange={(event) => setFullName(event.target.value)}
          error={errors.fields.full_name}
        />
        <Input
          label="Mobile (optional)"
          name="mobile"
          type="tel"
          autoComplete="tel"
          hint="Synthetic number only, if you add one."
          value={mobile}
          onChange={(event) => setMobile(event.target.value)}
          error={errors.fields.mobile}
        />
        <PasswordField
          label="Password"
          name="password"
          autoComplete="new-password"
          required
          hint="At least 10 characters, with upper and lower case letters, a digit or a symbol. Do not reuse a real password."
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          error={errors.fields.password}
        />
        <PasswordField
          label="Confirm password"
          name="confirm_password"
          autoComplete="new-password"
          required
          value={confirmPassword}
          onChange={(event) => setConfirmPassword(event.target.value)}
          error={errors.fields.confirm_password}
        />
        <Button type="submit" loading={submitting} className="w-full">
          Create account
        </Button>
      </form>
    </AuthCard>
  );
}
