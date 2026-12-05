
import { useState } from 'react';
import { useSession } from '../auth/session';
import { useQuery } from '@tanstack/react-query';
import { NavLink } from 'react-router-dom';

import {
  Activity,
  BrainCircuit
} from 'lucide-react';

import { apiRequest } from '../api/client';

interface HealthResponse {
  status: string;
  service: string;
  redis: string;
}

export default function Header() {
  const { user, logout } = useSession();
  const [signingOut, setSigningOut] = useState(false);
  const [logoutError, setLogoutError] = useState(false);

  async function signOut() {
    setSigningOut(true);
    setLogoutError(false);
    try {
      await logout();
    } catch {
      setLogoutError(true);
    } finally {
      setSigningOut(false);
    }
  }

  const health = useQuery({
    queryKey: ['health'],

    queryFn: () =>
      apiRequest<HealthResponse>('/health'),

    refetchInterval: 30000,
    retry: false,
  });

  return (
    <header className="border-b border-slate-800
      bg-[#0d1424] px-6 py-4">

      <div className="flex items-center
        justify-between">

        <div className="flex items-center gap-3">

          <BrainCircuit
            className="text-indigo-400"
            size={22}
          />

          <span className="font-semibold">
            Research Intelligence Platform
          </span>

        </div>

        <div className="flex items-center gap-2
          text-xs">

          <Activity
            size={16}
            className={
              health.isSuccess
                ? 'text-emerald-400'
                : 'text-red-400'
            }
          />

          <span className="text-slate-400">
            {health.isPending
              ? 'Connecting'
              : health.isSuccess
                ? 'Backend online'
                : 'Backend offline'}
          </span>

        </div>

      </div>

      <div className="mt-3 flex flex-wrap items-center justify-end gap-3 text-sm">
        <span className="min-w-0 break-all text-slate-300">{user?.email}</span>
        <button className="rounded-md border border-slate-700 px-3 py-1.5 hover:bg-slate-800"
          disabled={signingOut} onClick={() => void signOut()}>
          {signingOut ? 'Signing out?' : 'Sign out'}
        </button>
        {logoutError && <p role="alert" className="text-red-300">Unable to sign out. Try again.</p>}
      </div>

      <nav className="md:hidden flex
        gap-5 text-sm mt-4 text-slate-400">

        <NavLink to="/">Workspace</NavLink>
        <NavLink to="/documents">Documents</NavLink>
        <NavLink to="/settings">Settings</NavLink>
        <NavLink to="/analytics">Analytics</NavLink>

      </nav>

    </header>
  );
}
