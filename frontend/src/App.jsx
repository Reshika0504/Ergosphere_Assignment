import { NavLink, Route, Routes } from "react-router-dom";
import DashboardPage from "./pages/DashboardPage";
import BookDetailPage from "./pages/BookDetailPage";
import QaPage from "./pages/QaPage";

function App() {
  return (
    <div className="min-h-screen bg-[radial-gradient(circle_at_top,_rgba(180,90,60,0.22),_transparent_35%),linear-gradient(180deg,_#f7f1e8_0%,_#efe1cf_48%,_#e8d4bb_100%)] text-ink">
      <header className="border-b border-black/10 bg-paper/80 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-5">
          <div>
            <p className="font-display text-2xl tracking-wide">Book Intelligence Platform</p>
            <p className="text-sm text-ink/65">Scrape, enrich, retrieve, and answer with citations.</p>
          </div>
          <nav className="flex gap-2 text-sm">
            <NavItem to="/">Dashboard</NavItem>
            <NavItem to="/qa">Q&amp;A</NavItem>
          </nav>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-6 py-8">
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/books/:bookId" element={<BookDetailPage />} />
          <Route path="/qa" element={<QaPage />} />
        </Routes>
      </main>
    </div>
  );
}

function NavItem({ to, children }) {
  return (
    <NavLink
      to={to}
      className={({ isActive }) =>
        `rounded-full px-4 py-2 transition ${isActive ? "bg-ink text-paper" : "bg-white/60 hover:bg-white"}`
      }
    >
      {children}
    </NavLink>
  );
}

export default App;

