import { useEffect, useState } from "react";
import BookCard from "../components/BookCard";
import SectionCard from "../components/SectionCard";
import { getBooks, getStats, loadSamples, uploadBook } from "../api";

function DashboardPage() {
  const [books, setBooks] = useState([]);
  const [stats, setStats] = useState(null);
  const [search, setSearch] = useState("");
  const [form, setForm] = useState({ title: "", author: "", url: "", description: "" });
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  async function hydrate(query = "") {
    setLoading(true);
    setError("");
    try {
      const [booksResponse, statsResponse] = await Promise.all([getBooks(query), getStats()]);
      setBooks(booksResponse.results || booksResponse);
      setStats(statsResponse);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    hydrate();
  }, []);

  async function handleLoadSamples() {
    setSubmitting(true);
    try {
      await loadSamples();
      await hydrate(search);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setSubmitting(true);
    setError("");
    try {
      await uploadBook(form);
      setForm({ title: "", author: "", url: "", description: "" });
      await hydrate(search);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleSearch(event) {
    event.preventDefault();
    hydrate(search);
  }

  return (
    <div className="space-y-8">
      <section className="grid gap-6 lg:grid-cols-[1.35fr_0.95fr]">
        <div className="rounded-[36px] border border-black/10 bg-ink px-8 py-10 text-paper shadow-card">
          <p className="mb-3 text-sm uppercase tracking-[0.35em] text-sand">Full-stack AI workflow</p>
          <h1 className="max-w-2xl font-display text-5xl leading-tight">
            Index books, generate insights, and answer questions with cited retrieval.
          </h1>
          <p className="mt-4 max-w-2xl text-paper/75">
            The backend stores book metadata in Django, chunks descriptions for vector retrieval, and serves summary,
            genre, sentiment, and related-book intelligence through REST APIs.
          </p>
          <div className="mt-8 grid gap-3 sm:grid-cols-3">
            <StatPill label="Books" value={stats?.total_books ?? "-"} />
            <StatPill label="Chunks" value={stats?.total_chunks ?? "-"} />
            <StatPill label="Chats" value={stats?.total_conversations ?? "-"} />
          </div>
        </div>

        <SectionCard
          title="Ingest Books"
          action={
            <button
              onClick={handleLoadSamples}
              disabled={submitting}
              className="rounded-full bg-ember px-4 py-2 text-sm font-semibold text-white disabled:opacity-60"
            >
              {submitting ? "Working..." : "Load Samples"}
            </button>
          }
        >
          <form className="space-y-3" onSubmit={handleSubmit}>
            <Input name="title" value={form.title} onChange={setForm} placeholder="Title" />
            <Input name="author" value={form.author} onChange={setForm} placeholder="Author" />
            <Input name="url" value={form.url} onChange={setForm} placeholder="Book URL (Goodreads/Open Library)" />
            <textarea
              value={form.description}
              onChange={(event) => setForm((current) => ({ ...current, description: event.target.value }))}
              placeholder="Optional description"
              rows={4}
              className="w-full rounded-2xl border border-black/10 bg-paper px-4 py-3 outline-none ring-0 placeholder:text-ink/40"
            />
            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-2xl bg-ink px-4 py-3 font-semibold text-paper disabled:opacity-60"
            >
              {submitting ? "Processing..." : "Upload and Process"}
            </button>
          </form>
        </SectionCard>
      </section>

      <SectionCard title="Catalog">
        <form onSubmit={handleSearch} className="mb-6 flex gap-3">
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search title, author, or description"
            className="flex-1 rounded-full border border-black/10 bg-paper px-5 py-3 outline-none"
          />
          <button className="rounded-full bg-moss px-5 py-3 text-sm font-semibold text-white">Search</button>
        </form>

        {error ? <p className="mb-4 rounded-2xl bg-red-100 px-4 py-3 text-sm text-red-700">{error}</p> : null}
        {loading ? <p>Loading books...</p> : null}

        {!loading && books.length === 0 ? (
          <p className="rounded-2xl bg-paper px-4 py-6 text-center text-ink/70">
            No books indexed yet. Load sample books or upload one manually.
          </p>
        ) : null}

        <div className="grid gap-5 lg:grid-cols-2">
          {books.map((book) => (
            <BookCard key={book.id} book={book} />
          ))}
        </div>
      </SectionCard>
    </div>
  );
}

function Input({ name, value, onChange, placeholder }) {
  return (
    <input
      value={value}
      onChange={(event) => onChange((current) => ({ ...current, [name]: event.target.value }))}
      placeholder={placeholder}
      className="w-full rounded-2xl border border-black/10 bg-paper px-4 py-3 outline-none placeholder:text-ink/40"
    />
  );
}

function StatPill({ label, value }) {
  return (
    <div className="rounded-3xl border border-white/10 bg-white/10 px-4 py-4">
      <p className="text-xs uppercase tracking-[0.25em] text-paper/60">{label}</p>
      <p className="mt-2 font-display text-3xl">{value}</p>
    </div>
  );
}

export default DashboardPage;

