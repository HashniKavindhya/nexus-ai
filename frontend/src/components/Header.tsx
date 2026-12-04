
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
