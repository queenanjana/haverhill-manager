import { useQuery } from "@tanstack/react-query";
import { useNavigate, useParams } from "react-router";

import type { User } from "../api/auth";
import { getItem } from "../api/items";
import { listMembers } from "../api/members";
import { ItemEditor } from "../components/items/ItemEditor";
import { Layout } from "../components/Layout";
import { RequireUser } from "../components/RequireUser";

/** REQ-036: a member opens one of their own items and changes any setting in the full editor; parents may
 * change any item. Others' items are shown read-only. */
function ItemView({ user, id }: { user: User; id: string }) {
  const navigate = useNavigate();
  const item = useQuery({ queryKey: ["item", id], queryFn: () => getItem(id) });
  const members = useQuery({ queryKey: ["members"], queryFn: listMembers });
  if (item.isError) return <p>This item is not available.</p>;
  if (!item.data || !members.data) return <p className="muted">Loading…</p>;
  const editable = user.role !== "member" || item.data.created_by === user.id;
  if (!editable) return <p>{item.data.title}: only a parent or the person who added it can change it.</p>;
  return (
    <ItemEditor user={user} members={members.data} item={item.data} onSaved={() => void navigate("/")} />
  );
}

export function ItemPage() {
  const { itemId = "" } = useParams();
  return (
    <RequireUser>
      {(user) => (
        <Layout title="Edit" user={user}>
          <ItemView user={user} id={itemId} />
        </Layout>
      )}
    </RequireUser>
  );
}
