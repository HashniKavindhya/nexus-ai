
import { apiRequest } from './client';

import type {
  Conversation,
  Message,
  ChatRequest,
} from '../types';

export function getConversations() {
  return apiRequest<Conversation[]>(
    '/conversations'
  );
}

export function createConversation(title: string) {
  return apiRequest<Conversation>(
    '/conversations',
    {
      method: 'POST',
      body: JSON.stringify({ title }),
    }
  );
}

export function getMessages(id: number) {
  return apiRequest<Message[]>(
    `/conversations/${id}/messages`
  );
}

export function sendMessage(
  conversationId: number,
  request: ChatRequest
) {
  return apiRequest<Message>(
    `/conversations/${conversationId}/chat`,
    {
      method: 'POST',
      body: JSON.stringify(request),
    }
  );
}

export function deleteConversation(id: number) {
  return apiRequest<unknown>(
    `/conversations/${id}`,
    {
      method: 'DELETE',
    }
  );
}
