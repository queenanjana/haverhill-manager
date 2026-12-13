import { Layout } from "../components/Layout";
import { RequireUser } from "../components/RequireUser";
import { displayZone, formatDateTime } from "../utils/datetime";

export function Home() {
  return (
    <RequireUser>
      {(user) => {
        const zone = displayZone(user.timezone, user.household_timezone);
        return (
          <Layout title={`Hi, ${user.display_name}`} user={user}>
            <p>You are signed in as {user.role === "admin" ? "an administrator" : user.role}.</p>
            {user.last_login_at && (
              <p className="muted">
                Signed in {formatDateTime(user.last_login_at, zone)} ({zone})
              </p>
            )}
          </Layout>
        );
      }}
    </RequireUser>
  );
}
