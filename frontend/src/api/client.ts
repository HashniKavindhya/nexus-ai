
let csrfToken: string | null = null;

export const SESSION_EXPIRED = 'nexusai:session-expired';

export function setCsrfToken(value: string | null) {
  csrfToken = value;
}

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

export async function apiFetch(
  endpoint: string,
  options: RequestInit = {}
): Promise<Response> {

  const headers = new Headers(options.headers);
  const method = (options.method ?? 'GET').toUpperCase();
  const publicAuth = endpoint === '/auth/login' || endpoint === '/auth/register';
  const requestToken = csrfToken;
  if (!['GET', 'HEAD', 'OPTIONS'].includes(method)) {
    headers.set('X-CSRF-Token', publicAuth ? '1' : requestToken ?? '');
  }

  if (!(options.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json');
  }

  const response = await fetch(
    `/api${endpoint}`,
    {
      ...options,
      headers,
      credentials: 'same-origin',
    }
  );

  if (!response.ok) {
    if (response.status === 401 && !endpoint.startsWith('/auth/') && requestToken === csrfToken) {
      window.dispatchEvent(new Event(SESSION_EXPIRED));
    }
    const error = await response.json().catch(() => null);

    const message =
      typeof error?.detail === 'string'
        ? error.detail
        : `Request failed: ${response.status}`;

    throw new ApiError(message, response.status);
  }

  return response;
}

export async function apiRequest<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const response = await apiFetch(endpoint, options);
  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}
