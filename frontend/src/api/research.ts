import { apiFetch, apiRequest } from './client';
import type { ChatRequest, Message } from '../types';

export type ResearchEvent =
  | { type: 'research_started' | 'cache_hit' | 'cancelled'; timestamp: string }
  | { type: 'stage_started' | 'stage_completed' | 'revision_requested'; stage: string; timestamp: string }
  | { type: 'error'; status: number; message: string; timestamp: string }
  | { type: 'final'; message: Message; replayed: boolean; timestamp: string };

export interface ResearchRequest {
  conversationId: number;
  requestId: string;
  payload: ChatRequest;
}

export function requestCancellation(run: ResearchRequest) {
  return apiRequest<{ cancellation_requested: boolean }>(
    `/conversations/${run.conversationId}/research/stream/${run.requestId}`,
    { method: 'DELETE', signal: AbortSignal.timeout(5000) }
  );
}

export async function readResearchStream(
  run: ResearchRequest,
  signal: AbortSignal,
  connected: () => void,
  onEvent: (event: ResearchEvent) => void
) {
  const { question, document_id, top_k } = run.payload;
  const response = await apiFetch(`/conversations/${run.conversationId}/research/stream`, {
    method: 'POST',
    body: JSON.stringify({ question, document_id, top_k, request_id: run.requestId }),
    signal,
  });
  if (!response.body || !response.headers.get('content-type')?.includes('text/event-stream')) {
    throw new Error('The server did not provide a research stream.');
  }
  connected();
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffered = '';
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) throw new Error('Connection closed before a result arrived. Reconnect to check the saved result.');
      buffered += value;
      let separator = buffered.indexOf('\n\n');
      while (separator >= 0) {
        const frame = buffered.slice(0, separator);
        buffered = buffered.slice(separator + 2);
        if (frame.startsWith('data: ')) {
          const event = JSON.parse(frame.slice(6)) as ResearchEvent;
          onEvent(event);
          if (event.type === 'final') return event.message;
          if (event.type === 'error') throw new Error(event.message);
          if (event.type === 'cancelled') throw new DOMException('Research stopped', 'AbortError');
        }
        separator = buffered.indexOf('\n\n');
      }
    }
  } finally {
    await reader.cancel().catch(() => undefined);
    reader.releaseLock();
  }
}
