import { useEffect, useRef, useState } from 'react';
import { readResearchStream, requestCancellation, type ResearchEvent, type ResearchRequest } from '../api/research';
import type { ChatRequest } from '../types';

type Status = 'Connecting' | 'Live' | 'Cancelling' | 'Cancelled' | 'Completed' | 'Interrupted';

export function useResearchStream() {
  const previous = useRef<ResearchRequest | null>(null);
  const controller = useRef<AbortController | null>(null);
  const [status, setStatus] = useState<Status | null>(null);
  const [events, setEvents] = useState<ResearchEvent[]>([]);
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => () => controller.current?.abort(), []);

  async function run(research: ResearchRequest) {
    const abort = new AbortController();
    controller.current = abort;
    previous.current = research;
    setStatus('Connecting');
    setEvents([]);
    setElapsed(0);
    const start = performance.now();
    const timer = window.setInterval(() => setElapsed(performance.now() - start), 250);
    try {
      const message = await readResearchStream(
        research, abort.signal, () => setStatus('Live'),
        event => setEvents(items => [...items, event])
      );
      setStatus('Completed');
      return message;
    } catch (error) {
      if (abort.signal.aborted || (error instanceof DOMException && error.name === 'AbortError')) {
        setStatus('Cancelled');
        return null;
      }
      setStatus('Interrupted');
      throw error;
    } finally {
      window.clearInterval(timer);
      setElapsed(performance.now() - start);
      controller.current = null;
    }
  }

  async function cancel() {
    const abort = controller.current;
    const research = previous.current;
    if (!abort || !research) return;
    setStatus('Cancelling');
    try {
      const result = await requestCancellation(research);
      if (!result.cancellation_requested) abort.abort();
    } catch {
      abort.abort();
    }
  }

  return {
    status, events, elapsed, cancel,
    start: (conversationId: number, payload: ChatRequest) => run({
      conversationId, payload, requestId: crypto.randomUUID(),
    }),
    reconnect: () => previous.current ? run(previous.current) : Promise.resolve(null),
    reset: () => { setStatus(null); setEvents([]); previous.current = null; },
  };
}
