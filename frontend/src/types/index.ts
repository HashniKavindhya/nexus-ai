
export interface ResearchDocument {
  id: number;
  title: string;
  filename: string;
  status: string;
  file_size: number | null;
  page_count: number;
  created_at: string;
}

export interface Citation {
  source_id: string;
  chunk_id: number;
  document_id: number;
  title: string;
  filename: string;
  page_number: number;
  text: string;
  similarity: number;
}

export interface AgentActivity {
  agent: string;
  status: string;
  message: string;
}

export interface ResearchResponse {
  question: string;
  answer: string;
  citations: Citation[];
  insufficient_evidence: boolean;
  retrieved_chunks: number;
  model: string;
  answer_model?: string | null;
  configured_model?: string;
  generation_attempts?: number;
  provider_attempts_this_request?: number;
  duration_ms?: number;
  fallback_count?: number;
  models_used?: string[];
  citation_repairs?: number;

  objective?: string;
  research_tasks?: string[];
  verification_status?: string;
  revision_count?: number;
  llm_calls?: number;
  agent_activity?: AgentActivity[];
}

export interface Conversation {
  id: number;
  title: string;
  created_at: string;
}

export type ResearchMode = 'quick' | 'research';

export interface Message {
  id: number;
  conversation_id: number;
  role: 'user' | 'assistant';
  content: string;
  mode: ResearchMode | null;
  response_data: ResearchResponse | null;
  cached: boolean;
  created_at: string;
}

export interface ChatRequest {
  question: string;
  document_id: number | null;
  top_k: number;
  mode: ResearchMode;
}
