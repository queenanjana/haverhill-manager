import { Navigate } from "react-router";

import { Layout } from "../components/Layout";
import { useCurrentUser, useSignOut } from "../hooks/useCurrentUser";
import { displayZone, formatDateTime } from "../utils/datetime";

export function Home() {
  const { user, loading } = useCurrentUser();
  const signOut = useSignOut();
  if (loading) return <Layout title="Loading…">{null}</Layout>;
  if (!user) return <Navigate to="/sign-in" replace />;
  const zone = displayZone(user.timezone, user.household_timezone);
  return (
    <Layout title={`Hi, ${user.display_name}`}>
      <p>You are signed in as {user.role === "admin" ? "an administrator" : user.role}.</p>
      {user.last_login_at && (
        <p className="muted">
          Signed in {formatDateTime(user.last_login_at, zone)} ({zone})
        </p>
      )}
      <button type="button" onClick={() => void signOut()}>
        Sign out
      </button>
    </Layout>
  );
}
