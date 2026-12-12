import { Link } from "react-router-dom";
import type { Project } from "../api";
import { timeAgo } from "../format";

export function LanguageDot({ language }: { language: string }) {
  if (!language) return null;
  return (
    <span className="lang">
      <span className="lang-dot" style={{ background: languageColor(language) }} />
      {language}
    </span>
  );
}

const COLORS: Record<string, string> = {
  Python: "#3572A5", R: "#198CE7", "Jupyter Notebook": "#DA5B0B", TypeScript: "#3178c6",
  JavaScript: "#f1e05a", HTML: "#e34c26", CSS: "#563d7c", SQL: "#e38c00", Java: "#b07219",
  "C++": "#f34b7d", C: "#555555", Go: "#00ADD8", Rust: "#dea584", Julia: "#a270ba", VBA: "#867db1",
};

export function languageColor(language: string) {
  return COLORS[language] ?? "#8b949e";
}

export function StatusBadge({ project }: { project: Project }) {
  if (project.status === "planned") return <span className="badge badge-muted">Planned</span>;
  if (project.status === "in_progress") return <span className="badge badge-muted">In progress</span>;
  if (project.is_featured) return <span className="badge">Featured</span>;
  return null;
}

export default function ProjectCard({ project }: { project: Project }) {
  return (
    <article className="card project-card">
      {project.image_url && <img className="project-image" src={project.image_url} alt="" loading="lazy" />}
      <div className="project-card-body">
        <div className="project-card-top">
          <h3>
            <Link to={`/projects/${project.slug}`} className="stretched">
              {project.title}
            </Link>
          </h3>
          <StatusBadge project={project} />
        </div>
        {(project.role || project.period) && (
          <p className="project-role">{[project.role, project.period].filter(Boolean).join(" · ")}</p>
        )}
        <p className="muted">{project.summary || "No description yet."}</p>
        {project.topics.length > 0 && (
          <ul className="tags">
            {project.topics.slice(0, 4).map((t) => (
              <li key={t}>{t}</li>
            ))}
          </ul>
        )}
        <div className="project-meta">
          <LanguageDot language={project.language} />
          {project.stars > 0 && <span>★ {project.stars}</span>}
          {project.repo_pushed_at && <span>Updated {timeAgo(project.repo_pushed_at)}</span>}
        </div>
      </div>
    </article>
  );
}
