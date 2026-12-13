import type { ReactNode } from "react";
import { NavLink } from "react-router";

import type { User } from "../../api/auth";
import { ConsoleLayout } from "../console/ConsoleLayout";

/** REQ-037: the console's System section, for administrators only. */
export function SystemLayout({ title, children }: { title: string; children: (user: User) => ReactNode }) {
  return (
    <ConsoleLayout title={`System: ${title}`}>
      {(user) =>
        user.role === "admin" ? (
          <>
            <nav className="nav sub" aria-label="System">
              <NavLink to="/console/system" end>
                Invitations
              </NavLink>
              <NavLink to="/console/system/users">Users</NavLink>
              <NavLink to="/console/system/settings">Settings</NavLink>
              <NavLink to="/console/system/audit">Audit log</NavLink>
              <NavLink to="/console/system/deliveries">Deliveries</NavLink>
              <NavLink to="/console/system/backups">Backups</NavLink>
            </nav>
            {children(user)}
          </>
        ) : (
          <p>Only an administrator can open System.</p>
        )
      }
    </ConsoleLayout>
  );
}
