import { useState, type FormEvent } from "react";
import { api, ApiError } from "../api";

type Status = { kind: "idle" | "sending" | "sent" } | { kind: "error"; message: string };

export default function ContactForm() {
  const [status, setStatus] = useState<Status>({ kind: "idle" });

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const data = Object.fromEntries(new FormData(form)) as Record<string, string>;
    setStatus({ kind: "sending" });
    try {
      await api.contact({ name: data.name, email: data.email, message: data.message, website: data.website ?? "" });
      form.reset();
      setStatus({ kind: "sent" });
    } catch (err) {
      const message =
        err instanceof ApiError && err.status === 429
          ? "Too many messages — please try again later."
          : "Couldn't send your message. Please check the fields and try again.";
      setStatus({ kind: "error", message });
    }
  }

  if (status.kind === "sent") {
    return <div className="card form-success">Thanks! Your message has been sent.</div>;
  }

  return (
    <form className="card contact-form" onSubmit={onSubmit}>
      <label>
        Name
        <input name="name" required maxLength={120} autoComplete="name" />
      </label>
      <label>
        Email
        <input name="email" type="email" required autoComplete="email" />
      </label>
      <label>
        Message
        <textarea name="message" required rows={5} maxLength={5000} />
      </label>
      {/* Honeypot: hidden from people, filled by bots. */}
      <input name="website" tabIndex={-1} autoComplete="off" className="hp" aria-hidden="true" />
      {status.kind === "error" && <p className="form-error" role="alert">{status.message}</p>}
      <button className="btn" disabled={status.kind === "sending"}>
        {status.kind === "sending" ? "Sending…" : "Send message"}
      </button>
    </form>
  );
}
