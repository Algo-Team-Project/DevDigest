const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000/api";

export type DocumentMeta = {
  document_id: string;
  title: string;
  duplicate: boolean;
  chunk_count: number;
};

export type Summary = {
  short_summary: string;
  detailed_summary: string;
  key_terms: string[];
  important_points: string[];
};

export type UsedChunk = {
  index: number;
  score: number;
  preview: string;
};

export type QuestionAnswer = {
  answer: string;
  used_chunks: UsedChunk[];
};

export type Classification = {
  document_type: string;
  difficulty: string;
  missing_information: string[];
  recommended_next_steps: string[];
};

export async function createDocument(title: string, content: string): Promise<DocumentMeta> {
  return request<DocumentMeta>("/documents", {
    method: "POST",
    body: JSON.stringify({ title: title || null, content })
  });
}

export async function summarizeDocument(documentId: string): Promise<Summary> {
  return request<Summary>(`/documents/${documentId}/summary`, { method: "POST" });
}

export async function askDocument(documentId: string, question: string): Promise<QuestionAnswer> {
  return request<QuestionAnswer>(`/documents/${documentId}/ask`, {
    method: "POST",
    body: JSON.stringify({ question })
  });
}

export async function classifyDocument(documentId: string): Promise<Classification> {
  return request<Classification>(`/documents/${documentId}/classify`, { method: "POST" });
}

async function request<T>(path: string, init: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init.headers
    }
  });

  if (!response.ok) {
    const message = await readErrorMessage(response);
    throw new Error(message);
  }

  return response.json() as Promise<T>;
}

async function readErrorMessage(response: Response): Promise<string> {
  try {
    const payload = (await response.json()) as { detail?: string };
    return payload.detail ?? `Request failed with status ${response.status}`;
  } catch {
    return `Request failed with status ${response.status}`;
  }
}

