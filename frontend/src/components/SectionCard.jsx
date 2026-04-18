function SectionCard({ title, action, children }) {
  return (
    <section className="rounded-[28px] border border-black/10 bg-white/70 p-6 shadow-card">
      <div className="mb-4 flex items-center justify-between gap-4">
        <h2 className="font-display text-2xl">{title}</h2>
        {action}
      </div>
      {children}
    </section>
  );
}

export default SectionCard;

