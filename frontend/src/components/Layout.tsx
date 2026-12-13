import type { ReactNode } from "react";

import type { User } from "../api/auth";
import { AppNav } from "./AppNav";

export function Layout({ title, user, children }: { title: string; user?: User; children: ReactNode }) {
  return (
    <main className="page">
      <header className="brand">Haverhill</header>
      {user && <AppNav user={user} />}
      <section className="card">
        <h1>{title}</h1>
        {children}
      </section>
    </main>
  );
}
