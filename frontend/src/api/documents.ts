
import { apiRequest } from './client';

import type {
  ResearchDocument
} from '../types';

export function getDocuments() {
  return apiRequest<ResearchDocument[]>(
    '/documents'
  );
}

export function uploadDocument(
  file: File,
  title: string
) {
  const formData = new FormData();

  formData.append('file', file);
  formData.append('title', title);

  return apiRequest<ResearchDocument>(
    '/documents/upload',
    {
      method: 'POST',
      body: formData,
    }
  );
}

export function indexDocument(id: number) {
  return apiRequest<{
    document_id: number;
    status: string;
    pages: number;
    chunks: number;
  }>(
    `/documents/${id}/index`,
    {
      method: 'POST',
    }
  );
}

export function deleteDocument(id: number) {
  return apiRequest<unknown>(
    `/documents/${id}`,
    {
      method: 'DELETE',
    }
  );
}
