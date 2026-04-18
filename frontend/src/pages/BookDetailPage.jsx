import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import SectionCard from "../components/SectionCard";
import { getBook, getRecommendations } from "../api";

function BookDetailPage() {
  const { bookId } = useParams();
  const [book, setBook] = useState(null);
  const [recommendations, setRecommendations] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    async function hydrate() {
      try {
        const [bookResponse, recommendationsResponse] = await Promise.all([
          getBook(bookId),
          getRecommendations(bookId),
        ]);
        setBook(bookResponse);
        setRecommendations(recommendationsResponse.recommendations || []);
      } catch (err) {
        setError(err.message);
      }
    }

    hydrate();
  }, [bookId]);

  if (error) {
    return <p className="rounded-2xl bg-red-100 px-4 py-3 text-red-700">{error}</p>;
  }

  if (!book) {
    return <p>Loading book details...</p>;
  }

  return (
    <div className="space-y-8">
      <Link to="/" className="inline-block rounded-full bg-white/70 px-4 py-2 text-sm">
        Back to dashboard
      </Link>

      <section className="grid gap-6 lg:grid-cols-[0.7fr_1.3fr]">
        <div className="rounded-[32px] border border-black/10 bg-white/70 p-6 shadow-card">
          <img
            src={book.cover_image_url || "https://placehold.co/360x520?text=Book"}
            alt={book.title}
            className="mx-auto h-[420px] w-full rounded-[28px] object-cover ring-1 ring-black/10"
          />
        </div>

        <SectionCard title={book.title}>
          <p className="text-sm uppercase tracking-[0.25em] text-ink/55">{book.author}</p>
          <div className="mt-4 flex flex-wrap gap-2 text-sm">
            <Badge>{book.genre || "Unclassified"}</Badge>
            <Badge>Rating {book.rating ?? "N/A"}</Badge>
            <Badge>{book.reviews_count || 0} reviews</Badge>
            <Badge>{book.sentiment || "Sentiment pending"}</Badge>
          </div>
          <p className="mt-6 text-base leading-7 text-ink/80">{book.description || "No description available."}</p>
          <div className="mt-6 grid gap-4 md:grid-cols-2">
            <InsightCard title="Summary" value={book.summary || "Not generated yet."} />
            <InsightCard title="Source URL" value={book.url || "No source URL stored."} />
          </div>
        </SectionCard>
      </section>

      <SectionCard title="Indexed Chunks">
        <div className="space-y-3">
          {(book.chunks || []).map((chunk) => (
            <article key={chunk.id} className="rounded-2xl bg-paper p-4">
              <p className="mb-2 text-xs uppercase tracking-[0.2em] text-ink/45">
                Chunk {chunk.chunk_index + 1} • {chunk.token_count} approx. tokens
              </p>
              <p className="text-sm leading-6 text-ink/80">{chunk.content}</p>
            </article>
          ))}
        </div>
      </SectionCard>

      <SectionCard title="Related Books">
        {recommendations.length === 0 ? (
          <p className="text-ink/65">No related books found yet. Add more books to improve recommendations.</p>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {recommendations.map((item) => (
              <Link key={item.id} to={`/books/${item.id}`} className="rounded-2xl bg-paper p-4 transition hover:bg-white">
                <p className="font-display text-xl">{item.title}</p>
                <p className="text-sm uppercase tracking-[0.2em] text-ink/55">{item.author}</p>
                <p className="mt-2 text-sm text-ink/75">{item.genre || "Unknown genre"}</p>
                <p className="mt-1 text-sm text-ember">Similarity {item.similarity}</p>
              </Link>
            ))}
          </div>
        )}
      </SectionCard>
    </div>
  );
}

function Badge({ children }) {
  return <span className="rounded-full bg-paper px-4 py-2">{children}</span>;
}

function InsightCard({ title, value }) {
  return (
    <div className="rounded-3xl bg-paper p-5">
      <p className="text-xs uppercase tracking-[0.25em] text-ink/45">{title}</p>
      <p className="mt-2 text-sm leading-6 text-ink/80">{value}</p>
    </div>
  );
}

export default BookDetailPage;

