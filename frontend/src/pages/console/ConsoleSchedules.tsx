import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import type { User } from "../../api/auth";
import { deleteItem, listItems, type Item } from "../../api/items";
import { listMembers } from "../../api/members";
import { ItemEditor } from "../../components/items/ItemEditor";
import { displayZone, formatDateTime } from "../../utils/datetime";
import { ConsoleLayout } from "./ConsoleLayout";
import { MEMBERS_KEY } from "./ConsoleMembers";

const KEY = ["items"] as const;

function Schedules({ user }: { user: User }) {
  const client = useQueryClient();
  const zone = displayZone(user.timezone, user.household_timezone);
  const items = useQuery({ queryKey: KEY, queryFn: listItems });
  const members = useQuery({ queryKey: MEMBERS_KEY, queryFn: listMembers });
  const [editing, setEditing] = useState<Item | "new" | null>(null);
  const refresh = () => client.invalidateQueries({ queryKey: KEY });
  const remove = useMutation({ mutationFn: deleteItem, onSuccess: refresh });
  const names = new Map((members.data ?? []).map((m) => [m.id, m.display_name]));
  const saved = () => {
    setEditing(null);
    void refresh();
  };
  return (
    <>
      <button type="button" onClick={() => setEditing("new")}>
        New task, event or reminder
      </button>
      {editing && members.data && (
        <ItemEditor
          key={editing === "new" ? "new" : editing.id}
          user={user}
          members={members.data}
          item={editing === "new" ? undefined : editing}
          onSaved={saved}
        />
      )}
      <ul className="rows">
        {items.data?.map((item) => (
          <li key={item.id}>
            <span>
              {item.title}
              <span className="muted">
                {" "}
                · {item.type} · {item.assignee_member_ids.map((id) => names.get(id) ?? "?").join(", ")}
                {item.next_occurrence_at && ` · next ${formatDateTime(item.next_occurrence_at, zone)}`}
              </span>
            </span>
            <span>
              <button type="button" className="link" onClick={() => setEditing(item)}>
                Edit
              </button>
              <button type="button" className="link" onClick={() => remove.mutate(item.id)}>
                Delete
              </button>
            </span>
          </li>
        ))}
      </ul>
    </>
  );
}

/** REQ-037: every member's items, including the ones kids made themselves. */
export function ConsoleSchedules() {
  return <ConsoleLayout title="Schedules">{(user) => <Schedules user={user} />}</ConsoleLayout>;
}
