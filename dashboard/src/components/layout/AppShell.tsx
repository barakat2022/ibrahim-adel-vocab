import { Link, NavLink, Outlet } from "react-router-dom";
import { useTheme } from "../../hooks/useTheme";
import ThemeToggle from "../ThemeToggle";

export default function AppShell() {
  const { theme, toggle } = useTheme();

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
          <ThemeToggle theme={theme} onToggle={toggle} />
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
