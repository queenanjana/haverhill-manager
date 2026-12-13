import { NavLink } from "react-router";

import type { User } from "../api/auth";
import { useSignOut } from "../hooks/useCurrentUser";

/** Navigation for signed-in screens. */
export function AppNav({ user }: { user: User }) {
  const signOut = useSignOut();
  return (
    <nav className="nav" aria-label="Main">
      <NavLink to="/" end>
        Home
      </NavLink>
      <NavLink to="/account">My account</NavLink>
      {user.role === "admin" && <NavLink to="/admin/invitations">Invitations</NavLink>}
      <button type="button" className="link" onClick={() => void signOut()}>
        Sign out
      </button>
    </nav>
  );
}
