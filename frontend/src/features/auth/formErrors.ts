import { ApiError } from '../../api/client';

export type FieldErrors = Record<string, string>;

export interface FormErrorState {
  message: string | null;
  fields: FieldErrors;
}

export const EMPTY_FORM_ERRORS: FormErrorState = { message: null, fields: {} };

/** Turns an ApiError envelope into a top-level message plus per-field messages. */
export function formErrorsFrom(error: unknown): FormErrorState {
  if (error instanceof ApiError) {
    const fields: FieldErrors = {};
    for (const detail of error.details) {
      if (
        typeof detail.field === 'string' &&
        typeof detail.issue === 'string' &&
        !(detail.field in fields)
      ) {
        fields[detail.field] = detail.issue;
      }
    }
    return { message: error.message, fields };
  }
  return { message: 'Something went wrong. Please try again.', fields: {} };
}
