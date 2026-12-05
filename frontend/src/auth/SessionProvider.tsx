import { useEffect, type ReactNode } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { apiRequest, ApiError, setCsrfToken, SESSION_EXPIRED } from '../api/client';
import { SessionContext, type Session } from './session';

const sessionKey = ['session'];
const sessionChangedKey = 'nexusai-session-changed';

function clearResearchState(queryClient: ReturnType<typeof useQueryClient>) {
  queryClient.removeQueries({ predicate: query => query.queryKey[0] !== 'session' });
  queryClient.getMutationCache().clear();
}

export default function SessionProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const session = useQuery({
    queryKey: sessionKey,
    queryFn: async ({ signal }) => {
      try {
        const current = await apiRequest<Session>('/auth/me', { signal });
        signal.throwIfAborted();
        setCsrfToken(current.csrf_token);
        return current;
      } catch (error) {
        signal.throwIfAborted();
        if (error instanceof ApiError && error.status === 401) {
          setCsrfToken(null);
          return null;
        }
        throw error;
      }
    },
    retry: false,
    staleTime: Infinity,
  });

  const { refetch } = session;

  useEffect(() => {
    const expire = () => {
      setCsrfToken(null);
      clearResearchState(queryClient);
      queryClient.setQueryData(sessionKey, null);
    };
    const refresh = (event: StorageEvent) => {
      if (event.key === sessionChangedKey) {
        expire();
        void refetch();
      }
    };
    window.addEventListener(SESSION_EXPIRED, expire);
    window.addEventListener('storage', refresh);
    return () => {
      window.removeEventListener(SESSION_EXPIRED, expire);
      window.removeEventListener('storage', refresh);
    };
  }, [queryClient, refetch]);

  function updateSession(current: Session | null) {
    setCsrfToken(current?.csrf_token ?? null);
    clearResearchState(queryClient);
    queryClient.setQueryData(sessionKey, current);
    try {
      localStorage.setItem(sessionChangedKey, String(Date.now()));
    } catch {
      // Cross-tab syncing is optional when browser storage is unavailable.
    }
  }

  async function logout() {
    try {
      await apiRequest('/auth/logout', { method: 'POST' });
    } catch (error) {
      if (!(error instanceof ApiError && error.status === 401)) throw error;
    }
    updateSession(null);
  }

  if (session.isPending || session.isError) {
    return (
      <main className="grid min-h-screen place-items-center bg-slate-950 px-6 text-slate-200">
        {session.isError ? (
          <div className="text-center">
            <p role="alert">Unable to connect to NexusAI.</p>
            <button className="mt-4 rounded-lg bg-indigo-600 px-4 py-2" onClick={() => void refetch()}>
              Try again
            </button>
          </div>
        ) : <p role="status">Checking your session…</p>}
      </main>
    );
  }

  return (
    <SessionContext.Provider value={{
      user: session.data?.user ?? null,
      setSession: updateSession,
      logout,
    }}>
      {children}
    </SessionContext.Provider>
  );
}
