import { Link } from "react-router-dom";

function BookCard({ book }) {
  return (
    <Link
      to={`/books/${book.id}`}
      className="group rounded-[28px] border border-black/10 bg-white/75 p-5 shadow-card transition hover:-translate-y-1 hover:bg-white"
    >
      <div className="flex gap-4">
        <img
          src={book.cover_image_url || "https://placehold.co/120x180?text=Book"}
          alt={book.title}
          className="h-36 w-24 rounded-2xl object-cover ring-1 ring-black/10"
        />
        <div className="min-w-0 flex-1">
          <div className="mb-2 flex items-start justify-between gap-3">
            <div>
              <h3 className="font-display text-xl leading-tight">{book.title}</h3>
              <p className="text-sm uppercase tracking-[0.2em] text-ink/60">{book.author}</p>
            </div>
            <span className="rounded-full bg-moss px-3 py-1 text-xs font-semibold text-white">
              {book.genre || "Unclassified"}
            </span>
          </div>
          <p className="line-clamp-4 text-sm text-ink/75">{book.description || "No description available."}</p>
          <div className="mt-4 flex flex-wrap gap-2 text-xs text-ink/70">
            <Badge label={`Rating ${book.rating ?? "N/A"}`} />
            <Badge label={`${book.reviews_count || 0} reviews`} />
            <Badge label={book.sentiment || "Sentiment pending"} />
          </div>
        </div>
      </div>
      <p className="mt-4 text-sm text-ember group-hover:translate-x-1 transition">View intelligence</p>
    </Link>
  );
}

function Badge({ label }) {
  return <span className="rounded-full bg-paper px-3 py-1">{label}</span>;
}

export default BookCard;

