import type { BadgeTone } from '../../components/ui';
import type { FormFieldRow } from '../../api/types';
import type { Answers, EvaluationSummary } from './api';

const STATUS: Record<string, { label: string; tone: BadgeTone; next: string }> = {
  DRAFT: { label: 'Draft', tone: 'neutral', next: 'Complete the application and submit it.' },
  SUBMITTED: { label: 'Submitted', tone: 'info', next: 'Waiting for checks to begin.' },
  AI_PROCESSING: { label: 'Checking documents', tone: 'info', next: 'Your documents are being read.' },
  CORRECTION_REQUIRED: {
    label: 'Correction required',
    tone: 'warning',
    next: 'An officer asked you to correct something.',
  },
  UNDER_REVIEW: { label: 'Under review', tone: 'info', next: 'An officer is reviewing it.' },
  APPROVED: { label: 'Approved', tone: 'success', next: 'Approved by the authorised officer.' },
  REJECTED: { label: 'Not approved', tone: 'danger', next: 'See the reason in the timeline.' },
  WITHDRAWN: { label: 'Withdrawn', tone: 'neutral', next: 'You withdrew this application.' },
};

export function statusInfo(status: string) {
  return STATUS[status] ?? { label: status, tone: 'neutral' as BadgeTone, next: '' };
}

export const typeLabel = (type: string) => (type === 'renewal' ? 'Renewal' : 'New application');

export const SUMMARY: Record<
  EvaluationSummary,
  { title: string; text: string; tone: 'info' | 'warning' }
> = {
  conditions_not_met: {
    title: 'One or more conditions do not appear to be met',
    text: 'Check that your answers are correct. You can still submit: an officer makes the decision.',
    tone: 'warning',
  },
  information_needed: {
    title: 'More information is needed',
    text: 'Complete the items marked “Your information needed” to finish this check.',
    tone: 'info',
  },
  officer_review: {
    title: 'An officer will look at some conditions',
    text: 'These conditions cannot be settled automatically. They are not a rejection.',
    tone: 'info',
  },
  no_problem_found: {
    title: 'No problem found so far',
    text: 'Officers still verify your details and documents before any decision.',
    tone: 'info',
  },
};

/** Mirrors the server rule: a question with `show_when` appears only for that answer. */
export function isVisible(field: FormFieldRow, answers: Answers): boolean {
  const rule = field.validation?.show_when as { fact: string; equals: unknown } | undefined;
  return !rule || answers[rule.fact] === rule.equals;
}

export function sectionLabel(section: string): string {
  const words = section.replace(/_/g, ' ');
  return words.charAt(0).toUpperCase() + words.slice(1);
}

export function answerText(field: FormFieldRow, answers: Answers): string {
  const value = answers[field.field_key];
  if (value === undefined || value === '') return 'Not answered';
  if (typeof value === 'boolean') return value ? 'Yes' : 'No';
  const option = field.options?.find((item) => item.value === value);
  return option ? String(option.label) : String(value);
}
