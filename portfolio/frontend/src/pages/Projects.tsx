import { useMemo } from "react";
import { useSearchParams } from "react-router-dom";
import { api } from "../api";
import { useAsync, useDocumentTitle } from "../hooks";
import ProjectCard, { languageColor } from "../components/ProjectCard";
import { ErrorState, Loading } from "../components/States";

const SORTS = {
  recent: { label: "Recently updated", ordering: "-repo_pushed_at" },
  stars: { label: "Most stars", ordering: "-stars" },
  name: { label: "Name", ordering: "title" },
} as const;
type SortKey = keyof typeof SORTS;

export default function Projects() {
  useDocumentTitle("Projects");
  const [params, setParams] = useSearchParams();
  const q = params.get("q") ?? "";
  const language = params.get("language") ?? "";
  const sort = (params.get("sort") as SortKey) in SORTS ? (params.get("sort") as SortKey) : "recent";

  const all = useAsync(() => api.projects(), []);
  const languages = useMemo(
    () => [...new Set((all.data ?? []).map((p) => p.language).filter(Boolean))].sort(),
    [all.data],
  );

  const { data, error, loading } = useAsync(() => {
    const query: Record<string, string> = { ordering: SORTS[sort].ordering };
    if (q) query.search = q;
    if (language) query.language = language;
    return api.projects(query);
  }, [q, language, sort]);

  const update = (key: string, value: string) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    setParams(next, { replace: true });
  };

  return (
    <section className="section">
      <div className="container">
        <h1>Projects</h1>
        <p className="muted">Everything I've built. New GitHub repositories appear here automatically.</p>

        <div className="filters">
          <input
            type="search"
            placeholder="Search projects…"
            aria-label="Search projects"
            value={q}
            onChange={(e) => update("q", e.target.value)}
          />
          <select aria-label="Sort" value={sort} onChange={(e) => update("sort", e.target.value)}>
            {Object.entries(SORTS).map(([key, s]) => (
              <option key={key} value={key}>{s.label}</option>
            ))}
          </select>
        </div>
        {languages.length > 1 && (
          <div className="chips" role="group" aria-label="Filter by language">
            <button className={!language ? "chip active" : "chip"} onClick={() => update("language", "")}>All</button>
            {languages.map((l) => (
              <button key={l} className={language === l ? "chip active" : "chip"} onClick={() => update("language", l)}>
                <span className="lang-dot" style={{ background: languageColor(l) }} /> {l}
              </button>
            ))}
          </div>
        )}

        {loading && <Loading />}
        {error && <ErrorState />}
        {data && data.length === 0 && <p className="muted">No projects match your filters.</p>}
        <div className="grid">
          {data?.map((p) => <ProjectCard key={p.slug} project={p} />)}
        </div>
      </div>
    </section>
  );
}
