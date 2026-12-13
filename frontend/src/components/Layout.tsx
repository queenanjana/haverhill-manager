import type { ReactNode } from "react";

export function Layout({ title, children }: { title: string; children: ReactNode }) {
  return (
    <main className="page">
      <header className="brand">Haverhill</header>
      <section className="card">
        <h1>{title}</h1>
        {children}
      </section>
    </main>
  );
}
