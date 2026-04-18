import { useEffect, useState } from "react";
import SectionCard from "../components/SectionCard";
import { askQuestion, getBooks, getChatHistory } from "../api";

const sessionId = "demo-session";

function QaPage() {
  const [books, setBooks] = useState([]);
  const [bookId, setBookId] = useState("");
  const [question, setQuestion] = useState("What is the tone of this book and why?");
  const [answer, setAnswer] = useState(null);
  const [history, setHistory] = useState([]);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  async function hydrateHistory() {
    try {
      const [booksResponse, historyResponse] = await Promise.all([getBooks(), getChatHistory(sessionId)]);
      setBooks(booksResponse.results || booksResponse);
      setHistory(historyResponse);
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    hydrateHistory();
  }, []);

  async function handleAsk(event) {
    event.preventDefault();
    setSubmitting(true);
    setError("");
    try {
      const response = await askQuestion({
        question,
        session_id: sessionId,
        book_id: bookId ? Number(bookId) : null,
      });
      setAnswer(response);
      await hydrateHistory();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="grid gap-8 lg:grid-cols-[1.15fr_0.85fr]">
      <SectionCard title="Ask The Book Corpus">
        <form className="space-y-4" onSubmit={handleAsk}>
          <select
            value={bookId}
            onChange={(event) => setBookId(event.target.value)}
            className="w-full rounded-2xl border border-black/10 bg-paper px-4 py-3 outline-none"
          >
            <option value="">All books</option>
            {books.map((book) => (
              <option key={book.id} value={book.id}>
                {book.title}
              </option>
            ))}
          </select>
          <textarea
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            rows={5}
            className="w-full rounded-2xl border border-black/10 bg-paper px-4 py-3 outline-none"
          />
          <button
            type="submit"
            disabled={submitting}
            className="rounded-2xl bg-ink px-5 py-3 font-semibold text-paper disabled:opacity-60"
          >
            {submitting ? "Answering..." : "Ask with RAG"}
          </button>
        </form>

        {error ? <p className="mt-4 rounded-2xl bg-red-100 px-4 py-3 text-red-700">{error}</p> : null}

        {answer ? (
          <div className="mt-6 space-y-4 rounded-[28px] bg-paper p-6">
            <div>
              <p className="text-xs uppercase tracking-[0.25em] text-ink/45">Answer</p>
              <p className="mt-2 leading-7 text-ink/85">{answer.answer}</p>
            </div>
            <div>
              <p className="text-xs uppercase tracking-[0.25em] text-ink/45">Sources</p>
              <div className="mt-2 flex flex-wrap gap-2">
                {answer.sources.map((source) => (
                  <span key={source} className="rounded-full bg-white px-3 py-1 text-sm">
                    {source}
                  </span>
                ))}
              </div>
            </div>
            <div className="space-y-3">
              {answer.chunks.map((chunk, index) => (
                <article key={`${chunk.book_title}-${index}`} className="rounded-2xl bg-white px-4 py-3">
                  <p className="mb-1 text-xs uppercase tracking-[0.2em] text-ink/45">
                    {chunk.book_title} | similarity {chunk.similarity}
                  </p>
                  <p className="text-sm leading-6 text-ink/80">{chunk.content}</p>
                </article>
              ))}
            </div>
          </div>
        ) : null}
      </SectionCard>

      <SectionCard title="Chat History">
        <div className="space-y-4">
          {history.length === 0 ? <p className="text-ink/65">No questions asked yet.</p> : null}
          {history.map((item) => (
            <article key={item.id} className="rounded-2xl bg-paper p-4">
              <p className="text-xs uppercase tracking-[0.2em] text-ink/45">{new Date(item.created_at).toLocaleString()}</p>
              <p className="mt-2 font-semibold">{item.question}</p>
              <p className="mt-2 text-sm leading-6 text-ink/80">{item.answer}</p>
            </article>
          ))}
        </div>
      </SectionCard>
    </div>
  );
}

export default QaPage;
