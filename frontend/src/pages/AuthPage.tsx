import { useState, type FormEvent } from 'react';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { BrainCircuit } from 'lucide-react';
import { apiRequest } from '../api/client';
import { useSession, type Session } from '../auth/session';

export default function AuthPage({ registration = false }: { registration?: boolean }) {
  const { user, setSession } = useSession();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  const [registered, setRegistered] = useState(false);

  if (user) return <Navigate to="/" replace />;

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPending(true);
    setError('');
    try {
      const options = { method: 'POST', body: JSON.stringify({ email, password }) };
      if (registration && !registered) {
        await apiRequest('/auth/register', options);
        setRegistered(true);
      }
      setSession(await apiRequest<Session>('/auth/login', options));
      navigate('/', { replace: true });
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Unable to continue. Try again.');
    } finally {
      setPending(false);
    }
  }

  const title = registration && !registered ? 'Create your account' : 'Sign in';
  const inputClass = 'mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2.5 text-slate-100 outline-none focus:border-indigo-400';

  return (
    <main className="grid min-h-screen place-items-center bg-slate-950 px-4 py-12 text-slate-100">
      <section className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900 p-6 shadow-xl sm:p-9">
        <div className="flex items-center gap-2 text-lg font-semibold">
          <BrainCircuit className="text-indigo-400" aria-hidden /> NexusAI
        </div>
        <h1 className="mt-6 text-3xl font-semibold">{title}</h1>
        <p className="mt-2 text-sm text-slate-400">Access your documents, conversations, and research reports.</p>
        <form className="mt-7 space-y-5" onSubmit={submit}>
          <label className="block text-sm font-medium">
            Email
            <input className={inputClass} type="email" autoComplete="email" required maxLength={254}
              value={email} onChange={event => setEmail(event.target.value)} />
          </label>
          <label className="block text-sm font-medium">
            Password
            <input className={inputClass} type="password" required minLength={registration ? 12 : 1}
              maxLength={128} autoComplete={registration ? 'new-password' : 'current-password'}
              value={password} onChange={event => setPassword(event.target.value)} />
            {registration && <span className="mt-2 block text-xs text-slate-400">Use 12 to 128 characters.</span>}
          </label>
          {registered && <p role="status" className="text-sm text-slate-300">Account created. Sign in to continue.</p>}
          {error && <p role="alert" className="text-sm text-red-300">{error}</p>}
          <button type="submit" disabled={pending}
            className="w-full rounded-lg bg-indigo-600 px-4 py-3 text-sm font-semibold hover:bg-indigo-500 disabled:opacity-60">
            {pending ? 'Please wait…' : title}
          </button>
        </form>
        <Link className="mt-6 inline-block text-sm font-medium text-indigo-300 hover:underline"
          to={registration ? '/login' : '/register'}>
          {registration ? 'Already have an account? Sign in' : 'New to NexusAI? Create an account'}
        </Link>
      </section>
    </main>
  );
}
