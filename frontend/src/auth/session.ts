import { createContext, useContext } from 'react';

export interface User {
  id: number;
  email: string;
}

export interface Session {
  user: User;
  csrf_token: string;
}

export const SessionContext = createContext<{
  user: User | null;
  setSession: (session: Session) => void;
  logout: () => Promise<void>;
} | null>(null);

export function useSession() {
  const context = useContext(SessionContext);
  if (!context) throw new Error('Session provider is missing');
  return context;
}
