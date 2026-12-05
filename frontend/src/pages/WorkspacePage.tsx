
import { useState } from 'react';

import {
  useQuery,
  useMutation,
  useQueryClient,
} from '@tanstack/react-query';

import {
  BrainCircuit,
  Plus,
  Send,
  LoaderCircle,
  BookOpen,
  CheckCircle2,
  MessageSquare,
  Network,
  Zap,
} from 'lucide-react';

import ResearchTimeline from '../components/ResearchTimeline';
import { useResearchStream } from '../hooks/useResearchStream';

import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

import {
  getConversations,
  createConversation,
  getMessages,
  sendMessage,
} from '../api/conversations';

import { getDocuments } from '../api/documents';
import { apiFetch, ApiError } from '../api/client';

import type {
  ResearchMode,
} from '../types';

import {
  // Existing imports...
  Download,
} from 'lucide-react';

export default function WorkspacePage() {

  const [conversationId, setConversationId] =
    useState<number | null>(null);

  const [question, setQuestion] =
    useState('');

  const [mode, setMode] =
    useState<ResearchMode>('quick');

  const [documentId, setDocumentId] =
    useState<number | null>(null);

  const queryClient = useQueryClient();
  const research = useResearchStream();

  const conversations = useQuery({
    queryKey: ['conversations'],
    queryFn: getConversations,
  });

  const documents = useQuery({
    queryKey: ['documents'],
    queryFn: getDocuments,
  });

  const messages = useQuery({
    queryKey: ['messages', conversationId],

    queryFn: () =>
      getMessages(conversationId!),

    enabled: conversationId !== null,
  });

  const createMutation = useMutation({
    mutationFn: createConversation,

    onSuccess: conversation => {
      research.reset();

      setConversationId(conversation.id);

      queryClient.invalidateQueries({
        queryKey: ['conversations'],
      });

    },
  });

  const chatMutation = useMutation({

    mutationFn: async (text: string | undefined) => {
      if (text === undefined) return research.reconnect();

      let id = conversationId;

      if (id === null) {

        const conversation =
          await createConversation(
            text.slice(0, 80)
          );

        id = conversation.id;

        setConversationId(id);

        queryClient.invalidateQueries({
          queryKey: ['conversations'],
        });
      }

      const payload = {
        question: text,
        document_id: documentId,
        top_k: 5,
        mode,
      };
      if (mode === 'research') return research.start(id, payload);
      research.reset();
      return sendMessage(id, payload);
    },

    onSuccess: message => {
      if (!message) return;
      void queryClient.invalidateQueries({ queryKey: ['analytics'] });

      setQuestion('');

      queryClient.invalidateQueries({
        queryKey: [
          'messages',
          message.conversation_id,
        ],
      });

    },
  });

  const error = chatMutation.error;
  const reportMutation = useMutation({
    mutationFn: async (messageId: number) => {
      const response = await apiFetch(`/reports/messages/${messageId}/pdf`);
      const url = URL.createObjectURL(await response.blob());
      const link = document.createElement('a');
      link.href = url;
      link.download = `nexusai-report-${messageId}.pdf`;
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    },
  });

  const busy =
    chatMutation.isPending ||
    createMutation.isPending;

  return (

    <div className="grid xl:grid-cols-[240px_1fr]
      gap-6 max-w-7xl mx-auto">

      <aside className="rounded-xl
        border border-slate-800
        bg-slate-900 p-4 self-start">

        <button
          disabled={busy}
          onClick={() =>
            createMutation.mutate(
              'New Research'
            )
          }
          className="w-full flex
            justify-center items-center
            gap-2 bg-indigo-600
            rounded-lg py-3"
        >
          <Plus size={18} />
          New Research
        </button>

        <p className="text-xs uppercase
          text-slate-500 mt-6 mb-3">
          Conversations
        </p>

        {(conversations.data ?? []).map(c => (

          <button
            key={c.id}
            disabled={busy}
            onClick={() => {

              research.reset();
              setConversationId(c.id);
              chatMutation.reset();

            }}
            className={`
              w-full text-left flex
              items-center gap-2
              rounded-lg p-3 mb-1 text-sm
              ${
                conversationId === c.id
                  ? 'bg-indigo-500/15 text-indigo-300'
                  : 'text-slate-400 hover:bg-slate-800'
              }
            `}
          >

            <MessageSquare
              size={16}
              className="shrink-0"
            />

            <span className="truncate">
              {c.title}
            </span>

          </button>

        ))}

      </aside>

      <section className="min-w-0
        rounded-xl border border-slate-800
        bg-slate-900 overflow-hidden">

        <div className="border-b
          border-slate-800 p-5">

          <h1 className="text-xl font-semibold
            flex items-center gap-2">

            <BrainCircuit
              className="text-indigo-400"
            />

            Research Workspace

          </h1>

          <div className="flex flex-wrap
            items-center gap-3 mt-5">

            {([
              {
                value: 'quick',
                label: 'Quick Chat',
                icon: Zap,
              },
              {
                value: 'research',
                label: 'Deep Research',
                icon: Network,
              },
            ] as const).map(option => (

              <button
                key={option.value}
                disabled={busy}
                onClick={() =>
                  setMode(option.value)
                }
                className={`
                  flex items-center gap-2
                  px-4 py-2 rounded-lg text-sm
                  ${
                    mode === option.value
                      ? 'bg-indigo-600 text-white'
                      : 'bg-slate-800 text-slate-400'
                  }
                `}
              >

                <option.icon size={16} />
                {option.label}

              </button>

            ))}

            <select
              aria-label="Select research document"
              disabled={busy}
              value={documentId ?? ''}
              onChange={event =>
                setDocumentId(
                  event.target.value
                    ? Number(event.target.value)
                    : null
                )
              }
              className="bg-slate-950
                border border-slate-700
                rounded-lg p-2 text-sm
                max-w-full"
            >

              <option value="">
                All indexed documents
              </option>

              {(documents.data ?? [])
                .filter(d =>
                  d.status === 'indexed'
                )
                .map(d => (

                  <option key={d.id} value={d.id}>
                    {d.title}
                  </option>

                ))}

            </select>

          </div>

        </div>

        <div className="min-h-96 max-h-[65vh]
          overflow-y-auto p-5 space-y-5">

          {conversationId !== null &&
            messages.isPending && (

            <p className="text-slate-400">
              Loading messages...
            </p>

          )}

          {messages.isError && (

            <p className="text-red-400">
              {messages.error.message}
            </p>

          )}

          {(messages.data ?? []).length === 0 &&
            !chatMutation.isPending &&
            !messages.isError && (

            <div className="py-16
              text-center text-slate-400">

              <BrainCircuit
                size={54}
                className="mx-auto
                  text-indigo-400 mb-5"
              />

              <h2 className="text-xl
                text-slate-200 font-semibold">

                What would you like to research?

              </h2>

              <p className="text-sm mt-3">
                Ask questions about your uploaded PDFs.
              </p>

            </div>

          )}

          {(messages.data ?? []).map(message => (

            <article
              key={message.id}
              className={`
                rounded-xl p-4
                ${
                  message.role === 'user'
                    ? 'bg-indigo-950/60 ml-5'
                    : 'bg-slate-950 border border-slate-800'
                }
              `}
            >

              <div className="flex
                items-center gap-2 mb-3">

                <span className="text-sm
                  font-semibold text-indigo-300">

                  {message.role === 'user'
                    ? 'You'
                    : 'NexusAI'}

                </span>

                {message.cached && (

                  <span className="text-xs
                    text-emerald-400">
                    Cached response
                  </span>

                )}

              </div>

              <div className="text-sm
                leading-relaxed break-words
                [&_p]:mb-3
                [&_ul]:list-disc
                [&_ol]:list-decimal
                [&_li]:ml-5
                [&_pre]:overflow-x-auto
                [&_h2]:font-bold
                [&_h3]:font-semibold
                [&_a]:text-indigo-400">

                {message.role === 'user'
                  ? <p className="whitespace-pre-wrap">
                      {message.content}
                    </p>
                  : <ReactMarkdown
                      skipHtml
                      disallowedElements={['img']}
                      components={{ a: ({ node: _node, ...props }) => <a {...props} rel="noreferrer" /> }}
                      remarkPlugins={[remarkGfm]}
                    >
                      {message.content}
                    </ReactMarkdown>}

              </div>

              {message.response_data
                ?.agent_activity && (

                <details className="mt-5
                  rounded-lg border
                  border-slate-800 p-3">

                  <summary className="cursor-pointer
                    text-sm text-indigo-300">
                    Agent execution history
                  </summary>

                  <div className="mt-3 space-y-3">

                    {message.response_data
                      .agent_activity
                      .map((agent, index) => (

                        <div
                          key={index}
                          className="flex gap-2"
                        >

                          <CheckCircle2
                            size={16}
                            className="text-emerald-400
                              shrink-0 mt-1"
                          />

                          <div>

                            <p className="text-sm">
                              {agent.agent}
                            </p>

                            <p className="text-xs
                              text-slate-500">
                              {agent.message}
                            </p>

                          </div>

                        </div>

                      ))}

                  </div>

                </details>

              )}

              {(message.response_data
                ?.citations.length ?? 0) > 0 && (

                <div className="mt-5 space-y-2">

                  <h3 className="text-sm
                    font-semibold text-slate-400">
                    Supporting Sources
                  </h3>

                  {message.response_data
                    ?.citations.map(citation => (

                      <details
                        key={citation.source_id}
                        className="rounded-lg
                          border border-slate-800
                          p-3"
                      >

                        <summary className="text-xs
                          text-indigo-300
                          cursor-pointer">

                          <BookOpen
                            size={14}
                            className="inline mr-2"
                          />

                          [{citation.source_id}]
                          {' '}
                          {citation.title}
                          {' · Page '}
                          {citation.page_number}

                        </summary>

                        <p className="text-xs
                          text-slate-400 mt-3">

                          {citation.text}

                        </p>

                      </details>

                    ))}

                </div>

              )}

              {message.response_data
                ?.verification_status && (

                <p className="mt-4 text-xs
                  text-slate-400">

                  Verification:
                  {' '}
                  {message.response_data
                    .verification_status}

                  {' · LLM calls: '}

                  {message.response_data.llm_calls}

                </p>

              )}


              {message.response_data && (

                <div className="mt-4 flex flex-wrap
                gap-2 text-xs text-slate-400">

                  <span className="bg-slate-800
                  rounded-md px-2 py-1">

                  Answer model: {message.response_data.configured_model
                    ? message.response_data.answer_model ?? 'Unavailable'
                    : message.response_data.model}
                  {message.response_data.provider_attempts_this_request !== undefined && (
                    <> ? {message.response_data.provider_attempts_this_request} provider attempts</>
                  )}

                </span>

                  {Boolean(
                  message.response_data.citation_repairs
                  ) && (

                    <span className="bg-amber-500/10
                     text-amber-300 rounded-md px-2 py-1">

                      Citation repaired

                      </span>

                      )}

                      </div>

                  )}      



              {message.role === 'assistant' &&
              message.response_data && (

                <div className="mt-5 border-t
                 border-slate-800 pt-4">

                  <button
                    type="button"
                    onClick={() => reportMutation.mutate(message.id)}
                    disabled={reportMutation.isPending}
                    className="inline-flex items-center
                    gap-2 rounded-lg bg-slate-800
                     hover:bg-slate-700 px-4 py-2
                      text-sm text-indigo-300"
                    > 

                    <Download size={16} />

                    Download PDF Report

                  </button>
                  {reportMutation.variables === message.id && reportMutation.isError && (
                    <p role="alert" className="mt-2 text-sm text-red-300">{reportMutation.error.message}</p>
                  )}

                  </div>

              )}


              

            </article>

          ))}

          {research.status && (
            <ResearchTimeline status={research.status} elapsed={research.elapsed} events={research.events}
              cancel={() => void research.cancel()} reconnect={() => chatMutation.mutate(undefined)} />
          )}

          {chatMutation.isPending && !research.status && (

            <div className="rounded-xl
              bg-slate-950 p-4 space-y-3">

              <p className="text-sm">
                {chatMutation.variables}
              </p>

              <div className="flex items-center
                gap-3 text-indigo-300">

                <LoaderCircle
                  className="animate-spin"
                  size={19}
                />

                {mode === 'research'
                  ? 'Running research workflow...'
                  : 'Generating answer...'}

              </div>

            </div>

          )}

        </div>

        {error && (

          <div role="alert"
            className="mx-5 mb-4
              rounded-lg border border-amber-800
              bg-amber-950/30 p-4
              text-sm text-amber-300">

            {error instanceof ApiError &&
              error.status === 429

              ? 'AI quota exceeded. Try again when your quota is available or use an eligible model with a higher limit.'

              : error.message}

          </div>

        )}

        {createMutation.isError && (

          <p className="mx-5 text-sm text-red-400">
            {createMutation.error.message}
          </p>

        )}

        <form
          className="border-t border-slate-800
            p-5 flex gap-3"
          onSubmit={event => {

            event.preventDefault();

            if (question.trim() && !busy) {

              chatMutation.mutate(
                question.trim()
              );

            }

          }}
        >

          <textarea
            value={question}
            disabled={busy}
            maxLength={2000}
            onChange={event =>
              setQuestion(event.target.value)
            }
            placeholder="Ask a research question..."
            rows={2}
            className="flex-1 min-w-0
              bg-slate-950 rounded-xl
              border border-slate-700
              p-3 resize-none outline-none
              focus:border-indigo-500"
          />

          <button
            type="submit"
            disabled={
              busy || !question.trim()
            }
            className="bg-indigo-600
              hover:bg-indigo-500
              rounded-xl px-5"
          >

            <Send size={20} />

          </button>

        </form>

      </section>

    </div>

  );
}
