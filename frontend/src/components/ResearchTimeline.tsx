import type { ResearchEvent } from '../api/research';

const stageLabels: Record<string, string> = {
  planner: 'Planning', retriever: 'Retrieving evidence', researcher: 'Research',
  analyst: 'Analysis', verifier: 'Verification', revision: 'Revision', reporter: 'Preparing report',
};

export default function ResearchTimeline({ status, elapsed, events, cancel, reconnect }: {
  status: string;
  elapsed: number;
  events: ResearchEvent[];
  cancel: () => void;
  reconnect: () => void;
}) {
  const progress = events.filter(event => 'stage' in event || event.type === 'cache_hit');
  return (
    <section aria-label="Live research progress" className="rounded-xl border border-slate-800 bg-slate-950 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p role="status" className="font-medium">Research ? {status}</p>
        <p className="text-sm tabular-nums text-slate-400">{(elapsed / 1000).toFixed(1)} s</p>
      </div>
      <ol aria-live="polite" className="mt-2 space-y-1 text-sm text-slate-400">
        {progress.map((event, index) => (
          <li key={index}>
            {event.type === 'cache_hit' ? 'Reusing a validated cached result' :
              event.type === 'revision_requested' ? 'Revision requested' :
                'stage' in event && `${stageLabels[event.stage] ?? event.stage} ? ${event.type === 'stage_started' ? 'Started' : 'Completed'}`}
          </li>
        ))}
      </ol>
      {['Connecting', 'Live', 'Cancelling'].includes(status) && (
        <button type="button" disabled={status === 'Cancelling'} onClick={cancel}
          className="mt-3 rounded-lg border border-slate-700 px-3 py-1.5 text-sm">
          Cancel research
        </button>
      )}
      {['Interrupted', 'Cancelled'].includes(status) && (
        <button type="button" onClick={reconnect}
          className="mt-3 rounded-lg border border-indigo-700 px-3 py-1.5 text-sm text-indigo-300">
          Reconnect to this request
        </button>
      )}
    </section>
  );
}
