
import { useQuery } from '@tanstack/react-query';

import {
  Files,
  Database,
  MessageSquare,
  Zap,
  Network,
  Layers,
} from 'lucide-react';

import { apiRequest } from '../api/client';


interface AnalyticsOverview {

  total_documents: number;
  indexed_documents: number;
  total_chunks: number;
  total_conversations: number;
  total_answers: number;
  cached_answers: number;
  quick_answers: number;
  research_answers: number;
  cache_hit_rate: number;
  generation_attempts: number;
  fallback_calls: number;
  average_generation_ms: number | null;
  answer_models: { model: string; answers: number }[];

}


export default function AnalyticsPage() {

  const analytics = useQuery({

    queryKey: ['analytics'],

    queryFn: () =>
      apiRequest<AnalyticsOverview>(
        '/analytics/overview'
      ),

    staleTime: 0,

  });


  if (analytics.isPending) {

    return <p>Loading analytics...</p>;

  }


  if (analytics.isError) {

    return (
      <p className="text-red-400">
        {analytics.error.message}
      </p>
    );

  }


  const data = analytics.data;


  const metrics = [

    {
      label: 'Total Documents',
      value: data.total_documents,
      icon: Files,
    },

    {
      label: 'Indexed Documents',
      value: data.indexed_documents,
      icon: Files,
    },

    {
      label: 'Knowledge Chunks',
      value: data.total_chunks,
      icon: Database,
    },

    {
      label: 'Conversations',
      value: data.total_conversations,
      icon: MessageSquare,
    },

    {
      label: 'Generated Answers',
      value: data.total_answers,
      icon: Network,
    },

    {
      label: 'Cached Answers',
      value: data.cached_answers,
      icon: Layers,
    },

  ];


  const maxAnswers = Math.max(
    data.quick_answers,
    data.research_answers,
    1
  );


  return (

    <div className="max-w-6xl mx-auto
      space-y-6">

      <div>

        <h1 className="text-3xl font-bold">
          Research Analytics
        </h1>

        <p className="text-slate-400 mt-2">
          Monitor your research workspace.
        </p>

      </div>


      <div className="grid sm:grid-cols-2
        lg:grid-cols-3 gap-4">

        {metrics.map(metric => (

          <div
            key={metric.label}
            className="bg-slate-900
              border border-slate-800
              rounded-xl p-5"
          >

            <metric.icon
              className="text-indigo-400"
              size={24}
            />

            <p className="text-sm
              text-slate-400 mt-4">

              {metric.label}

            </p>

            <p className="text-3xl
              font-bold mt-2">

              {metric.value}

            </p>

          </div>

        ))}

      </div>


      <section className="rounded-xl border border-slate-800 bg-slate-900 p-6">
        <h2 className="font-semibold">Generation activity</h2>
        <dl className="mt-4 grid gap-3 text-sm sm:grid-cols-3">
          <div><dt className="text-slate-400">Provider attempts</dt><dd>{data.generation_attempts}</dd></div>
          <div><dt className="text-slate-400">Successful fallback calls</dt><dd>{data.fallback_calls}</dd></div>
          <div><dt className="text-slate-400">Average generation time</dt>
            <dd>{data.average_generation_ms === null ? '?' : (data.average_generation_ms / 1000).toFixed(1) + ' s'}</dd></div>
        </dl>
        {data.answer_models.length > 0 && (
          <ul className="mt-4 space-y-2 text-sm">
            {data.answer_models.map(item => (
              <li className="flex justify-between gap-4 text-slate-300" key={item.model}>
                <span>{item.model}</span><span>{item.answers} answers</span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <div className="grid md:grid-cols-2
        gap-5">

        <section className="bg-slate-900
          border border-slate-800
          rounded-xl p-6">

          <h2 className="font-semibold mb-6">
            Research Mode Usage
          </h2>

          {[
            {
              label: 'Quick Chat',
              value: data.quick_answers,
              color: 'bg-indigo-500',
              icon: Zap,
            },
            {
              label: 'Deep Research',
              value: data.research_answers,
              color: 'bg-cyan-500',
              icon: Network,
            },
          ].map(item => (

            <div
              key={item.label}
              className="mb-6"
            >

              <div className="flex
                items-center gap-2
                text-sm mb-2">

                <item.icon size={16} />

                {item.label}

                <span className="ml-auto">

                  {item.value}

                </span>

              </div>

              <div className="h-3
                bg-slate-800 rounded-full
                overflow-hidden">

                <div
                  className={`h-full ${item.color}`}
                  style={{
                    width:
                      `${item.value / maxAnswers * 100}%`
                  }}
                />

              </div>

            </div>

          ))}

        </section>


        <section className="bg-slate-900
          border border-slate-800
          rounded-xl p-6">

          <h2 className="font-semibold">
            Cache Performance
          </h2>

          <p className="text-5xl font-bold
            text-emerald-400 mt-6">

            {data.cache_hit_rate}%

          </p>

          <p className="text-sm
            text-slate-400 mt-3">

            Saved answers served from cache

          </p>

          <div className="h-3
            bg-slate-800 rounded-full
            mt-5 overflow-hidden">

            <div
              className="bg-emerald-500 h-full"
              style={{
                width: `${data.cache_hit_rate}%`
              }}
            />

          </div>

          <p className="text-xs
            text-slate-500 mt-4">

            {data.cached_answers} of
            {' '}
            {data.total_answers} saved answers

          </p>

        </section>

      </div>

    </div>

  );

}
