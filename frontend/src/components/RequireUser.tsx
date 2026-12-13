import type { ReactNode } from "react";
import { Navigate } from "react-router";

import type { User } from "../api/auth";
import { useCurrentUser } from "../hooks/useCurrentUser";
import { Layout } from "./Layout";

/** Renders its children for a signed-in user (optionally only administrators); otherwise loading or sign-in. */
export function RequireUser({
  adminOnly = false,
  children,
}: {
  adminOnly?: boolean;
  children: (user: User) => ReactNode;
}) {
  const { user, loading } = useCurrentUser();
  if (loading) return <Layout title="Loading…">{null}</Layout>;
  if (!user) return <Navigate to="/sign-in" replace />;
  if (adminOnly && user.role !== "admin")
    return (
      <Layout title="Not allowed" user={user}>
        <p>Only an administrator can open this page.</p>
      </Layout>
    );
  return <>{children(user)}</>;
}
