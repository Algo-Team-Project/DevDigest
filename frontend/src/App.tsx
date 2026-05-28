import {
  AlertCircle,
  CheckCircle2,
  FileText,
  Loader2,
  MessageSquareText,
  Send,
  Sparkles,
  Tags
} from "lucide-react";
import { FormEvent, useMemo, useState } from "react";
import {
  Classification,
  DocumentMeta,
  QuestionAnswer,
  Summary,
  askDocument,
  classifyDocument,
  createDocument,
  summarizeDocument
} from "./api";

type BusyState = "idle" | "saving" | "summary" | "classify" | "ask";

type AnswerHistoryItem = QuestionAnswer & {
  question: string;
};

const SAMPLE_DOCUMENT = `# DevDigest API

## Installation

Install dependencies, configure the environment variables, and start the FastAPI backend before running the React frontend.

## API Usage

The backend exposes document creation, summary, question answering, and classification endpoints. Requests and responses use JSON.

## Implementation Order

Start with document hashing, greedy chunking, keyword retrieval, and then connect the Solar service.`;

function App() {
  const [title, setTitle] = useState("DevDigest API Notes");
  const [content, setContent] = useState(SAMPLE_DOCUMENT);
  const [documentMeta, setDocumentMeta] = useState<DocumentMeta | null>(null);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [classification, setClassification] = useState<Classification | null>(null);
  const [question, setQuestion] = useState("What should I implement first?");
  const [answers, setAnswers] = useState<AnswerHistoryItem[]>([]);
  const [busyState, setBusyState] = useState<BusyState>("idle");
  const [error, setError] = useState<string | null>(null);

  const isBusy = busyState !== "idle";
  const canUseDocument = documentMeta !== null && !isBusy;
  const documentStats = useMemo(() => {
    const words = content.trim() ? content.trim().split(/\s+/).length : 0;
    return { characters: content.length, words };
  }, [content]);

  async function handleCreateDocument(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await runAction("saving", async () => {
      const created = await createDocument(title, content);
      setDocumentMeta(created);
      setSummary(null);
      setClassification(null);
      setAnswers([]);
    });
  }

  async function handleSummary() {
    if (!documentMeta) {
      return;
    }
    await runAction("summary", async () => {
      setSummary(await summarizeDocument(documentMeta.document_id));
    });
  }

  async function handleClassification() {
    if (!documentMeta) {
      return;
    }
    await runAction("classify", async () => {
      setClassification(await classifyDocument(documentMeta.document_id));
    });
  }

  async function handleAsk(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!documentMeta || !question.trim()) {
      return;
    }
    await runAction("ask", async () => {
      const answer = await askDocument(documentMeta.document_id, question.trim());
      setAnswers((current) => [{ ...answer, question: question.trim() }, ...current]);
    });
  }

  async function runAction(nextBusyState: BusyState, action: () => Promise<void>) {
    setBusyState(nextBusyState);
    setError(null);
    try {
      await action();
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : "Unexpected request failure.");
    } finally {
      setBusyState("idle");
    }
  }

  return (
    <main className="app-shell">
      <section className="top-bar">
        <div>
          <p className="eyebrow">Paris Baguette knowledge bakery</p>
          <h1>DevDigest</h1>
        </div>
        <div className="status-strip" aria-live="polite">
          {documentMeta ? (
            <>
              <CheckCircle2 size={18} />
              <span>{documentMeta.chunk_count} chunks ready</span>
            </>
          ) : (
            <>
              <FileText size={18} />
              <span>No document loaded</span>
            </>
          )}
        </div>
      </section>

      {error && (
        <section className="alert" role="alert">
          <AlertCircle size={18} />
          <span>{error}</span>
        </section>
      )}

      <div className="workspace">
        <section className="panel document-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">Input</p>
              <h2>Document</h2>
            </div>
            <div className="stats">
              <span>{documentStats.words} words</span>
              <span>{documentStats.characters} chars</span>
            </div>
          </div>

          <form onSubmit={handleCreateDocument} className="document-form">
            <label>
              Title
              <input
                value={title}
                onChange={(event) => setTitle(event.target.value)}
                placeholder="Optional document title"
                disabled={isBusy}
              />
            </label>
            <label>
              Content
              <textarea
                value={content}
                onChange={(event) => setContent(event.target.value)}
                placeholder="Paste a technical document or Markdown content..."
                disabled={isBusy}
              />
            </label>
            <button type="submit" className="primary-button" disabled={isBusy || !content.trim()}>
              {busyState === "saving" ? <Loader2 className="spin" size={18} /> : <FileText size={18} />}
              Process document
            </button>
          </form>

          {documentMeta && (
            <div className="metadata">
              <span>{documentMeta.title}</span>
              <code>{documentMeta.document_id.slice(0, 12)}</code>
              {documentMeta.duplicate && <strong>Duplicate detected</strong>}
            </div>
          )}
        </section>

        <section className="panel insight-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">Assistant</p>
              <h2>Summary & Classification</h2>
            </div>
            <div className="actions">
              <button type="button" onClick={handleSummary} disabled={!canUseDocument}>
                {busyState === "summary" ? <Loader2 className="spin" size={17} /> : <Sparkles size={17} />}
                Summary
              </button>
              <button type="button" onClick={handleClassification} disabled={!canUseDocument}>
                {busyState === "classify" ? <Loader2 className="spin" size={17} /> : <Tags size={17} />}
                Classify
              </button>
            </div>
          </div>

          <div className="insight-grid">
            <article className="result-block">
              <h3>Summary</h3>
              {summary ? (
                <>
                  <p className="lead">{summary.short_summary}</p>
                  <p>{summary.detailed_summary}</p>
                  <TagList items={summary.key_terms} />
                  <BulletList items={summary.important_points} />
                </>
              ) : (
                <EmptyState text="Generate a summary after processing a document." />
              )}
            </article>

            <article className="result-block">
              <h3>Classification</h3>
              {classification ? (
                <>
                  <div className="classification-line">
                    <span>{classification.document_type}</span>
                    <strong>{classification.difficulty}</strong>
                  </div>
                  <h4>Missing or ambiguous information</h4>
                  <BulletList items={classification.missing_information} />
                  <h4>Recommended next steps</h4>
                  <BulletList items={classification.recommended_next_steps} />
                </>
              ) : (
                <EmptyState text="Classify the document to see type, difficulty, and next actions." />
              )}
            </article>
          </div>
        </section>

        <section className="panel qa-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">Retrieval Q&A</p>
              <h2>Ask the document</h2>
            </div>
          </div>

          <form onSubmit={handleAsk} className="question-form">
            <input
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder="Ask a focused technical question..."
              disabled={!documentMeta || isBusy}
            />
            <button type="submit" disabled={!canUseDocument || !question.trim()}>
              {busyState === "ask" ? <Loader2 className="spin" size={18} /> : <Send size={18} />}
              Ask
            </button>
          </form>

          <div className="answer-list">
            {answers.length === 0 ? (
              <EmptyState text="Answers will show the generated response and the ranked source chunks." />
            ) : (
              answers.map((item, index) => (
                <article className="answer" key={`${item.question}-${index}`}>
                  <div className="question-line">
                    <MessageSquareText size={17} />
                    <h3>{item.question}</h3>
                  </div>
                  <p>{item.answer}</p>
                  <div className="source-list">
                    {item.used_chunks.map((chunk) => (
                      <div className="source" key={chunk.index}>
                        <span>Chunk {chunk.index}</span>
                        <strong>Score {chunk.score}</strong>
                        <p>{chunk.preview}</p>
                      </div>
                    ))}
                  </div>
                </article>
              ))
            )}
          </div>
        </section>
      </div>
    </main>
  );
}

function EmptyState({ text }: { text: string }) {
  return <p className="empty-state">{text}</p>;
}

function BulletList({ items }: { items: string[] }) {
  return (
    <ul className="bullet-list">
      {items.map((item) => (
        <li key={item}>{item}</li>
      ))}
    </ul>
  );
}

function TagList({ items }: { items: string[] }) {
  return (
    <div className="tag-list">
      {items.map((item) => (
        <span key={item}>{item}</span>
      ))}
    </div>
  );
}

export default App;

