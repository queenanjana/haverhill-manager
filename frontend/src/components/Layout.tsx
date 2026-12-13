import type { ReactNode } from "react";

import type { User } from "../api/auth";
import { useOnline } from "../utils/online";
import { AppNav } from "./AppNav";

export function Layout({ title, user, children }: { title: string; user?: User; children: ReactNode }) {
  const online = useOnline();
  return (
    <main className="page">
      <header className="brand">Haverhill</header>
      {!online && (
        <p className="offline" role="status">
          You are offline. You are seeing the last saved copy, and changes cannot be saved until you
          reconnect.
        </p>
      )}
      {user && <AppNav user={user} />}
      <section className="card">
        <h1>{title}</h1>
        {children}
      </section>
    </main>
  );
}
