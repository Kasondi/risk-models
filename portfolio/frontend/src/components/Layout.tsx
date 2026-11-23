import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useOutletContext } from "react-router-dom";
import { api, type Profile } from "../api";
import { useAsync } from "../hooks";

export function useProfile() {
  return useOutletContext<Profile | undefined>();
}

export default function Layout() {
  const { data: profile } = useAsync(() => api.profile(), []);
  const [menuOpen, setMenuOpen] = useState(false);
  const location = useLocation();

  useEffect(() => {
    setMenuOpen(false);
    if (location.hash) {
      document.getElementById(location.hash.slice(1))?.scrollIntoView({ behavior: "smooth" });
    } else {
      window.scrollTo(0, 0);
    }
  }, [location.pathname, location.hash]);

  const initials = (profile?.name ?? "Portfolio")
    .split(/\s+/)
    .map((w) => w[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  return (
    <>
      <header className="site-header">
        <div className="container nav">
          <Link to="/" className="brand" aria-label="Home">
            <span className="brand-mark">{initials}</span>
            <span className="brand-name">{profile?.name ?? "Portfolio"}</span>
          </Link>
          <button
            className="menu-toggle"
            aria-expanded={menuOpen}
            aria-controls="primary-nav"
            onClick={() => setMenuOpen((o) => !o)}
          >
            <span className="sr-only">Menu</span>
            <svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true">
              <path d="M4 7h16M4 12h16M4 17h16" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
            </svg>
          </button>
          <nav id="primary-nav" className={menuOpen ? "open" : ""}>
            <NavLink to="/projects">Projects</NavLink>
            <Link to="/#experience">Experience</Link>
            <Link to="/#skills">Skills</Link>
            <Link to="/#contact" className="btn btn-small">Contact</Link>
          </nav>
        </div>
      </header>
      <main>
        <Outlet context={profile} />
      </main>
      <footer className="site-footer">
        <div className="container footer-inner">
          <span>© {new Date().getFullYear()} {profile?.name}</span>
          <span className="muted">Projects update automatically from GitHub.</span>
        </div>
      </footer>
    </>
  );
}
