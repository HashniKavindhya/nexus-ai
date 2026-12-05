
import { useQuery } from '@tanstack/react-query';

import {
  Database,
  Server,
  ShieldCheck,
} from 'lucide-react';

import { apiRequest } from '../api/client';

interface HealthResponse {
  status: string;
  service: string;
  redis: string;
  postgres: string;
  schema: string;
  llm: string;
}

export default function SettingsPage() {

  const health = useQuery({
    queryKey: ['health'],
    queryFn: () =>
      apiRequest<HealthResponse>('/health'),
  });

  return (

    <div className="max-w-4xl mx-auto
      space-y-6">

      <h1 className="text-3xl font-bold">
        Settings
      </h1>

      <div className="rounded-xl
        border border-slate-800
        bg-slate-900 p-6 space-y-5">

        <h2 className="font-semibold">
          System Status
        </h2>

        <div className="flex items-center
          gap-3">

          <Server className="text-indigo-400" />

          <span>FastAPI Backend</span>

          <span className="ml-auto
            text-slate-400">

            {health.isPending
              ? 'Checking...'
              : health.isSuccess
                ? 'Connected'
                : 'Unavailable'}

          </span>

        </div>

        <div className="flex items-center gap-3">

          <Database className="text-red-400" />

          <span>Redis (cache and sign-in limits)</span>

          <span className="ml-auto
            text-slate-400">

            {health.data?.redis ?? 'Unknown'}

          </span>

        </div>

      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900 p-6 space-y-3">
        <h2 className="font-semibold">Readiness</h2>
        <dl className="grid grid-cols-2 gap-2 text-sm">
          <dt>Application</dt><dd>{health.data?.status ?? 'Unknown'}</dd>
          <dt>PostgreSQL</dt><dd>{health.data?.postgres ?? 'Unknown'}</dd>
          <dt>Database schema</dt><dd>{health.data?.schema ?? 'Unknown'}</dd>
          <dt>Gemini observation</dt><dd>{health.data?.llm?.replaceAll('_', ' ') ?? 'Unknown'}</dd>
        </dl>
      </div>

      <div className="rounded-xl
        border border-slate-800
        bg-slate-900 p-6">

        <h2 className="font-semibold
          flex items-center gap-3">

          <ShieldCheck
            className="text-emerald-400"
          />

          AI Provider Configuration

        </h2>

        <p className="text-sm text-slate-400
          mt-4">

          The language model and API credentials
          are configured securely in the backend
          environment file.

        </p>

        <p className="text-sm text-slate-400 mt-2">

          API keys are never exposed to the browser.

        </p>

        <a
          href="https://aistudio.google.com/rate-limit"
          target="_blank"
          rel="noreferrer"
          className="inline-block mt-5
            text-sm text-indigo-400"
        >
          View Gemini API rate limits
        </a>

      </div>

    </div>
  );
}
