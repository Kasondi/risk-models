import { Link } from "react-router-dom";
import { api, type Skill } from "../api";
import { useAsync, useDocumentTitle } from "../hooks";
import { formatRange } from "../format";
import { useProfile } from "../components/Layout";
import ProjectCard from "../components/ProjectCard";
import Markdown from "../components/Markdown";
import ContactForm from "../components/ContactForm";
import { ErrorState, Loading } from "../components/States";

export default function Home() {
  const profile = useProfile();
  useDocumentTitle(profile ? `${profile.name} — ${profile.headline}` : undefined);

  return (
    <>
      <Hero />
      {profile?.bio && (
        <section id="about" className="section section-tight">
          <div className="container narrow-left">
            <h2>About me</h2>
            <Markdown>{profile.bio}</Markdown>
          </div>
        </section>
      )}
      <FeaturedProjects />
      <ExperienceSection />
      <SkillsSection />
      <section id="contact" className="section">
        <div className="container contact-grid">
          <div>
            <h2>Get in touch</h2>
            <p className="muted">
              Hiring for an internship, or want to talk about actuarial work or risk models? Send a message
              {profile?.email && (
                <>
                  {" "}or email <a href={`mailto:${profile.email}`}>{profile.email}</a>
                </>
              )}
              .
            </p>
          </div>
          <ContactForm />
        </div>
      </section>
    </>
  );
}

function Hero() {
  const profile = useProfile();

  return (
    <section className="hero">
      <div className={profile?.avatar_url ? "container hero-grid" : "container"}>
        <div>
          {profile?.location && <p className="eyebrow">{profile.location}</p>}
          <h1>{profile?.name ?? " "}</h1>
          <p className="lead">{profile?.headline}</p>
          {profile?.availability && (
            <p className="availability">
              <span className="pulse" aria-hidden="true" />
              {profile.availability}
            </p>
          )}
          <div className="actions">
            <Link to="/projects" className="btn">See my work</Link>
            {profile?.cv && (
              <a href={profile.cv} className="btn btn-ghost" target="_blank" rel="noreferrer">Download CV</a>
            )}
            {profile?.github_url && (
              <a href={profile.github_url} className="btn btn-ghost" target="_blank" rel="noreferrer">GitHub</a>
            )}
            {profile?.linkedin_url && (
              <a href={profile.linkedin_url} className="btn btn-ghost" target="_blank" rel="noreferrer">LinkedIn</a>
            )}
          </div>
        </div>
        {profile?.avatar_url && (
          <div className="hero-side">
            <img className="avatar" src={profile.avatar_url} alt={profile.name} />
          </div>
        )}
      </div>
    </section>
  );
}

function FeaturedProjects() {
  const { data, error, loading } = useAsync(() => api.projects(), []);
  const featured = data?.filter((p) => p.is_featured) ?? [];
  const shown = (featured.length ? featured : data ?? []).slice(0, 6);

  return (
    <section id="projects" className="section">
      <div className="container">
        <div className="section-head">
          <h2>{featured.length ? "Featured projects" : "Recent projects"}</h2>
          <Link to="/projects">All projects →</Link>
        </div>
        {loading && <Loading />}
        {error && <ErrorState />}
        {data && data.length === 0 && <p className="muted">Projects will appear here as soon as they are synced from GitHub.</p>}
        <div className="grid">
          {shown.map((p) => (
            <ProjectCard key={p.slug} project={p} />
          ))}
        </div>
      </div>
    </section>
  );
}

function ExperienceSection() {
  const exp = useAsync(() => api.experience(), []);
  const edu = useAsync(() => api.education(), []);
  if (!exp.data?.length && !edu.data?.length) return null;

  return (
    <section id="experience" className="section section-alt">
      <div className="container two-col">
        {!!exp.data?.length && (
          <div>
            <h2>Experience</h2>
            <ol className="timeline">
              {exp.data.map((e) => (
                <li key={e.id}>
                  <p className="timeline-date">{formatRange(e.start_date, e.end_date)}</p>
                  <h3>{e.role}</h3>
                  <p className="muted">
                    {e.organization}
                    {e.location && ` · ${e.location}`}
                  </p>
                  {e.description && <Markdown>{e.description}</Markdown>}
                </li>
              ))}
            </ol>
          </div>
        )}
        {!!edu.data?.length && (
          <div>
            <h2>Education</h2>
            <ol className="timeline">
              {edu.data.map((e) => (
                <li key={e.id}>
                  <p className="timeline-date">{formatRange(e.start_date, e.end_date)}</p>
                  <h3>{e.qualification}</h3>
                  {e.institution && <p className="muted">{e.institution}</p>}
                  {e.description && <Markdown>{e.description}</Markdown>}
                </li>
              ))}
            </ol>
          </div>
        )}
      </div>
    </section>
  );
}

function SkillsSection() {
  const { data } = useAsync(() => api.skills(), []);
  if (!data?.length) return null;
  const groups = data.reduce<Record<string, Skill[]>>((acc, s) => {
    (acc[s.category] ??= []).push(s);
    return acc;
  }, {});

  return (
    <section id="skills" className="section">
      <div className="container">
        <h2>Skills</h2>
        <div className="skills-grid">
          {Object.entries(groups).map(([category, skills]) => (
            <div key={category} className="card skill-group">
              <h3>{category}</h3>
              <ul>
                {skills.map((s) => (
                  <li key={s.id}>
                    <span>{s.name}</span>
                    {s.level > 0 && (
                      <span className="meter" aria-label={`${s.level} out of 5`}>
                        {[1, 2, 3, 4, 5].map((i) => (
                          <span key={i} className={i <= s.level ? "on" : ""} />
                        ))}
                      </span>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
