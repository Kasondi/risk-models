import { Link, useParams } from "react-router-dom";
import { api, ApiError } from "../api";
import { useAsync, useDocumentTitle } from "../hooks";
import { formatMonth } from "../format";
import Markdown from "../components/Markdown";
import { LanguageDot, StatusBadge } from "../components/ProjectCard";
import { ErrorState, Loading } from "../components/States";
import NotFound from "./NotFound";

export default function ProjectPage() {
  const { slug = "" } = useParams();
  const { data: p, error, loading } = useAsync(() => api.project(slug), [slug]);
  useDocumentTitle(p?.title);

  if (loading) return <Loading />;
  if (error instanceof ApiError && error.status === 404) return <NotFound />;
  if (error || !p) return <ErrorState />;

  return (
    <article className="section">
      <div className="container narrow">
        <Link to="/projects" className="back">← All projects</Link>
        <header className="project-header">
          <h1>{p.title}</h1>
          {(p.role || p.period) && (
            <p className="project-role">{[p.role, p.period].filter(Boolean).join(" · ")}</p>
          )}
          {p.summary && <p className="lead">{p.summary}</p>}
          <div className="project-meta">
            <LanguageDot language={p.language} />
            {p.stars > 0 && <span>★ {p.stars}</span>}
            {p.repo_created_at && <span>Started {formatMonth(p.repo_created_at)}</span>}
            {p.repo_pushed_at && <span>Last updated {formatMonth(p.repo_pushed_at)}</span>}
            <StatusBadge project={p} />
            {p.is_archived && <span className="badge">Archived</span>}
          </div>
          {p.topics.length > 0 && (
            <ul className="tags">
              {p.topics.map((t) => <li key={t}>{t}</li>)}
            </ul>
          )}
          <div className="actions">
            {p.homepage_url && <a className="btn" href={p.homepage_url} target="_blank" rel="noreferrer">View project ↗</a>}
            {p.repo_url && <a className="btn btn-ghost" href={p.repo_url} target="_blank" rel="noreferrer">View code on GitHub</a>}
          </div>
        </header>
        {p.image_url && <img className="project-hero-image" src={p.image_url} alt="" />}
        {p.description ? (
          <Markdown repo={p.repo_full_name || undefined}>{p.description}</Markdown>
        ) : (
          <p className="muted">More details coming soon.</p>
        )}
      </div>
    </article>
  );
}
