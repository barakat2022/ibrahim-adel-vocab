import { Link, NavLink, Outlet } from "react-router-dom";

export default function AppShell() {
  return (
    <div className="shell">
      <header className="site-header no-print">
        <Link to="/" className="brand">
          Ibrahim Adel <span>Vocab</span>
        </Link>
        <nav>
          <NavLink to="/" end>
            Notebook
          </NavLink>
          <NavLink to="/videos">Videos</NavLink>
        </nav>
      </header>
      <main className="page">
        <Outlet />
      </main>
      <footer className="site-footer no-print">
        Built from the Ibrahim Adel English course playlist · {new Date().getFullYear()}
      </footer>
    </div>
  );
}
