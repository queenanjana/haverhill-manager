import { NavLink } from "react-router";

import type { User } from "../api/auth";
import { useSignOut } from "../hooks/useCurrentUser";

/** Navigation for signed-in screens. */
export function AppNav({ user }: { user: User }) {
  const signOut = useSignOut();
  return (
    <nav className="nav" aria-label="Main">
      <NavLink to="/" end>
        Today
      </NavLink>
      <NavLink to="/calendar">Calendar</NavLink>
      <NavLink to="/dashboard">Dashboard</NavLink>
      <NavLink to="/practice">Practice</NavLink>
      <NavLink to="/points">Points</NavLink>
      {user.role === "member" && <NavLink to="/reports">Reports</NavLink>}
      {user.role !== "member" && <NavLink to="/console">Console</NavLink>}
      <NavLink to="/account" end>
        My account
      </NavLink>
      <NavLink to="/account/notifications">Notifications</NavLink>
      <button type="button" className="link" onClick={() => void signOut()}>
        Sign out
      </button>
    </nav>
  );
}
