export function Loading({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="state" role="status">
      <span className="spinner" aria-hidden="true" />
      {label}
    </div>
  );
}

export function ErrorState({ message = "Something went wrong loading this section." }: { message?: string }) {
  return (
    <div className="state state-error" role="alert">
      {message}
    </div>
  );
}
