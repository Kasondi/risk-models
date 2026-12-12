import { Link } from "react-router-dom";

export default function NotFound() {
  return (
    <section className="section">
      <div className="container narrow center">
        <h1>Page not found</h1>
        <p className="muted">That page doesn't exist (or the project was removed).</p>
        <Link to="/" className="btn">Back home</Link>
      </div>
    </section>
  );
}
