import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

import { createMember, deleteMember, listMembers } from "../../api/members";
import { Feedback, useAction } from "../../components/account/useAction";
import { ConsoleLayout } from "./ConsoleLayout";

export const MEMBERS_KEY = ["members"] as const;

function AddMember() {
  const client = useQueryClient();
  const [name, setName] = useState("");
  const [colour, setColour] = useState("#7C3AED");
  const [emoji, setEmoji] = useState("");
  const action = useAction("display_name");
  const submit = (event: FormEvent) => {
    event.preventDefault();
    void action.run(async () => {
      await createMember({ display_name: name, colour, avatar_emoji: emoji || null });
      setName("");
      setEmoji("");
      await client.invalidateQueries({ queryKey: MEMBERS_KEY });
      return "Added.";
    });
  };
  return (
    <form onSubmit={submit} className="stack" aria-label="Add a family member">
      <h2>Add a family member</h2>
      <label>
        Name
        <input name="display_name" required value={name} onChange={(e) => setName(e.target.value)} />
      </label>
      <label>
        Colour
        <input name="colour" type="color" value={colour} onChange={(e) => setColour(e.target.value)} />
      </label>
      <label>
        Emoji (optional)
        <input name="avatar_emoji" maxLength={4} value={emoji} onChange={(e) => setEmoji(e.target.value)} />
      </label>
      <Feedback error={action.error} message={action.message} />
      <button type="submit" disabled={action.busy}>
        Add member
      </button>
    </form>
  );
}

/** REQ-011: family member profiles. */
export function ConsoleMembers() {
  const client = useQueryClient();
  const members = useQuery({ queryKey: MEMBERS_KEY, queryFn: listMembers });
  const remove = useMutation({
    mutationFn: deleteMember,
    onSuccess: () => client.invalidateQueries({ queryKey: MEMBERS_KEY }),
  });
  return (
    <ConsoleLayout title="Members">
      {() => (
        <>
          <ul className="rows">
            {members.data?.map((m) => (
              <li key={m.id}>
                <span>
                  <span className="dot" style={{ background: m.colour }} aria-hidden />
                  {m.avatar_emoji} {m.display_name}
                  {m.linked_user_id && <span className="muted"> · has a sign-in</span>}
                </span>
                <button type="button" className="link" onClick={() => remove.mutate(m.id)}>
                  Remove
                </button>
              </li>
            ))}
          </ul>
          <AddMember />
        </>
      )}
    </ConsoleLayout>
  );
}
