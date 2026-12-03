
import { useState } from 'react';

import {
  useQuery,
  useMutation,
  useQueryClient,
} from '@tanstack/react-query';

import {
  Upload,
  FileText,
  Trash2,
  Database,
  LoaderCircle,
} from 'lucide-react';

import {
  getDocuments,
  uploadDocument,
  indexDocument,
  deleteDocument,
} from '../api/documents';

export default function DocumentsPage() {

  const [file, setFile] =
    useState<File | null>(null);

  const [title, setTitle] =
    useState('');

  const queryClient = useQueryClient();

  const documents = useQuery({
    queryKey: ['documents'],
    queryFn: getDocuments,
  });

  const refreshDocuments = () => {
    queryClient.invalidateQueries({
      queryKey: ['documents'],
    });
  };

  const uploadMutation = useMutation({
    mutationFn: ({
      file,
      title,
    }: {
      file: File;
      title: string;
    }) => uploadDocument(file, title),

    onSuccess: () => {
      setFile(null);
      setTitle('');
      refreshDocuments();
    },
  });

  const indexMutation = useMutation({
    mutationFn: indexDocument,
    onSuccess: refreshDocuments,
  });

  const deleteMutation = useMutation({
    mutationFn: deleteDocument,
    onSuccess: refreshDocuments,
  });

  const items = documents.data ?? [];

  const busy =
    uploadMutation.isPending ||
    indexMutation.isPending ||
    deleteMutation.isPending;

  const error =
    uploadMutation.error ||
    indexMutation.error ||
    deleteMutation.error ||
    documents.error;

  return (

    <div className="max-w-6xl mx-auto
      space-y-6">

      <div>
        <h1 className="text-3xl font-bold">
          Document Library
        </h1>

        <p className="text-slate-400 mt-2">
          Upload and index your research documents.
        </p>
      </div>

      <div className="grid sm:grid-cols-3
        gap-4">

        {[
          {
            label: 'Total Documents',
            value: items.length,
          },
          {
            label: 'Indexed Documents',
            value: items.filter(
              d => d.status === 'indexed'
            ).length,
          },
          {
            label: 'Total Pages',
            value: items.reduce(
              (sum, d) => sum + d.page_count, 0
            ),
          },
        ].map(stat => (

          <div
            key={stat.label}
            className="rounded-xl border
              border-slate-800 bg-slate-900 p-5"
          >
            <p className="text-sm text-slate-400">
              {stat.label}
            </p>

            <p className="text-3xl font-bold mt-2">
              {stat.value}
            </p>

          </div>

        ))}

      </div>

      <section className="rounded-xl border
        border-slate-800 bg-slate-900 p-6">

        <h2 className="text-lg font-semibold
          mb-5 flex items-center gap-2">

          <Upload size={20} />
          Upload a PDF

        </h2>

        <form
          className="space-y-4"
          onSubmit={event => {

            event.preventDefault();

            if (file && title.trim()) {
              uploadMutation.mutate({
                file,
                title: title.trim(),
              });
            }
          }}
        >

          <input
            type="text"
            value={title}
            maxLength={255}
            onChange={event =>
              setTitle(event.target.value)
            }
            placeholder="Document title"
            className="w-full rounded-lg
              bg-slate-950 border border-slate-700
              px-4 py-3 outline-none
              focus:border-indigo-500"
            required
          />

          <label className="flex flex-col
            items-center justify-center
            rounded-xl border-2 border-dashed
            border-slate-700 p-8
            hover:border-indigo-500
            cursor-pointer">

            <FileText
              size={36}
              className="text-indigo-400 mb-3"
            />

            <span>
              {file
                ? file.name
                : 'Click to select a PDF file'}
            </span>

            <span className="text-xs
              text-slate-500 mt-2">
              Maximum file size: 20 MB
            </span>

            <input
              type="file"
              accept=".pdf,application/pdf"
              className="hidden"
              onChange={event => {

                const selected =
                  event.target.files?.[0];

                setFile(selected ?? null);

                if (selected && !title) {
                  setTitle(
                    selected.name.replace(/\.pdf$/i, '')
                  );
                }

                event.target.value = '';
              }}
            />

          </label>

          <button
            type="submit"
            disabled={
              !file ||
              !title.trim() ||
              busy
            }
            className="rounded-lg bg-indigo-600
              hover:bg-indigo-500 px-5 py-3
              flex items-center gap-2"
          >

            {uploadMutation.isPending
              ? <LoaderCircle
                  className="animate-spin"
                  size={18}
                />
              : <Upload size={18} />}

            {uploadMutation.isPending
              ? 'Uploading...'
              : 'Upload Document'}

          </button>

        </form>

      </section>

      {error && (
        <div role="alert"
          className="rounded-lg bg-red-950/40
            border border-red-800 p-4
            text-red-300">

          {error.message}

        </div>
      )}

      <section className="rounded-xl
        border border-slate-800
        bg-slate-900 overflow-hidden">

        <div className="p-5 border-b
          border-slate-800">

          <h2 className="font-semibold">
            Research Documents
          </h2>

        </div>

        {documents.isPending && (
          <p className="p-6 text-slate-400">
            Loading documents...
          </p>
        )}

        {!documents.isPending &&
          !documents.isError &&
          items.length === 0 && (

          <p className="p-6 text-slate-400">
            No documents uploaded yet.
          </p>

        )}

        {items.map(document => (

          <div
            key={document.id}
            className="flex flex-wrap
              items-center gap-4 p-5
              border-b border-slate-800"
          >

            <FileText
              className="text-indigo-400"
              size={28}
            />

            <div className="flex-1 min-w-40">

              <p className="font-medium">
                {document.title}
              </p>

              <p className="text-xs
                text-slate-500 mt-1">

                {document.filename}
                {' · '}
                {document.page_count} pages

              </p>

            </div>

            <span className={`
              rounded-full px-3 py-1 text-xs
              ${
                document.status === 'indexed'
                  ? 'bg-emerald-500/10 text-emerald-400'
                  : 'bg-amber-500/10 text-amber-400'
              }
            `}>
              {document.status}
            </span>

            <button
              disabled={
                busy ||
                document.status === 'indexed'
              }
              onClick={() =>
                indexMutation.mutate(document.id)
              }
              className="flex items-center
                gap-2 text-sm rounded-lg
                bg-slate-800 px-3 py-2
                hover:bg-slate-700"
            >

              {indexMutation.isPending &&
                indexMutation.variables === document.id
                ? <LoaderCircle
                    size={16}
                    className="animate-spin"
                  />
                : <Database size={16} />}

              Index

            </button>

            <button
              aria-label={`Delete ${document.title}`}
              disabled={busy}
              onClick={() => {

                if (window.confirm(
                  `Delete "${document.title}"?`
                )) {
                  deleteMutation.mutate(document.id);
                }

              }}
              className="text-red-400
                hover:bg-red-500/10
                rounded-lg p-2"
            >

              <Trash2 size={18} />

            </button>

          </div>

        ))}

      </section>

    </div>
  );
}
