import type { ReactNode } from "react";
import { NavLink } from "react-router";

import type { User } from "../../api/auth";
import { Layout } from "../../components/Layout";
import { RequireUser } from "../../components/RequireUser";
import { TodayList } from "../Today";

/** REQ-037: the parent console. Guardians see Members, Schedules, Rewards and Reports; admins also System.
 * A `member` who opens a console address sees their own Today view instead. */
export function ConsoleLayout({ title, children }: { title: string; children: (user: User) => ReactNode }) {
  return (
    <RequireUser>
      {(user) =>
        user.role === "member" ? (
          <Layout title="Today" user={user}>
            <TodayList user={user} />
          </Layout>
        ) : (
          <Layout title={title} user={user}>
            <nav className="nav sub" aria-label="Console">
              <NavLink to="/console/members">Members</NavLink>
              <NavLink to="/console/schedules">Schedules</NavLink>
              <NavLink to="/console/rewards">Rewards</NavLink>
              <NavLink to="/console/reports">Reports</NavLink>
              {user.role === "admin" && <NavLink to="/console/system">System</NavLink>}
            </nav>
            {children(user)}
          </Layout>
        )
      }
    </RequireUser>
  );
}

export function ConsolePlaceholder({ title, text }: { title: string; text: string }) {
  return <ConsoleLayout title={title}>{() => <p className="muted">{text}</p>}</ConsoleLayout>;
}
