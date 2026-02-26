export default function Footer() {
  return (
    <footer className="border-t border-slate-200 bg-white">
      <div className="max-w-6xl mx-auto px-4 py-8 text-sm text-slate-600 flex flex-col md:flex-row items-center justify-between gap-3">
        <p>© {new Date().getFullYear()} DropLife</p>
        <div className="flex items-center gap-4">
          <a href="#" className="hover:text-[var(--primary)]">About</a>
          <a href="#" className="hover:text-[var(--primary)]">Privacy</a>
          <a href="#" className="hover:text-[var(--primary)]">Contact</a>
        </div>
      </div>
    </footer>
  );
}
