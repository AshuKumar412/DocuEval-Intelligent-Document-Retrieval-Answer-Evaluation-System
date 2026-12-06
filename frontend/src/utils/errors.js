/**
 * Centralized user-friendly error translator.
 * Converts technical HTTP/network/backend errors into clear end-user messages
 * without exposing URLs, stack traces, or infrastructure details.
 */

export function formatUserError(error) {
  const status = error?.response?.status;
  const rawDetail = error?.response?.data?.detail;
  const detail = typeof rawDetail === 'string' ? rawDetail : '';
  const lower = detail.toLowerCase();

  if (!error?.response) {
    return 'Unable to connect right now. Please try again.';
  }

  if (status === 401) {
    if (lower.includes('invalid email or password')) {
      return 'Invalid email or password.';
    }
    return 'Your session has expired. Please sign in again.';
  }

  if (status === 403) {
    return "You don't have permission to access this content.";
  }

  if (status === 404) {
    return 'The requested item could not be found.';
  }

  if (status === 409) {
    if (lower.includes('duplicate document')) {
      return 'This document has already been uploaded.';
    }
    if (lower.includes('email')) {
      return 'An account with this email address already exists.';
    }
    if (lower.includes('dataset')) {
      return 'A dataset with this name already exists.';
    }
    return 'This item already exists.';
  }

  if (status === 413 || lower.includes('exceeds limit')) {
    return 'This file exceeds the maximum allowed size.';
  }

  if (status === 400 || status === 422) {
    if (lower.includes('unsupported file extension') || lower.includes('invalid mime') || lower.includes('signature') || lower.includes('binary null')) {
      return 'This file format is not supported.';
    }
    if (lower.includes('empty')) {
      return 'The uploaded file appears to be empty.';
    }
    if (lower.includes('password') || lower.includes('email')) {
      return detail;
    }
    return 'Please check your input and try again.';
  }

  if (status === 424 || status === 503 || status === 504) {
    if (lower.includes('ollama') || lower.includes('model')) {
      return 'The AI assistant is temporarily unavailable. Please try again shortly.';
    }
    return 'DocuEval is temporarily unavailable. Please try again shortly.';
  }

  if (status === 429) {
    return 'Too many requests. Please wait a moment and try again.';
  }

  if (status >= 500) {
    return 'Something went wrong. Please try again.';
  }

  return 'Unable to complete your request. Please try again.';
}
