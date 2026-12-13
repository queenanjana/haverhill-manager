import { useQuery } from "@tanstack/react-query";
import { useParams } from "react-router";

import type { User } from "../api/auth";
import { getOccurrence } from "../api/occurrences";
import { Layout } from "../components/Layout";
import { RequireUser } from "../components/RequireUser";
import { displayZone } from "../utils/datetime";
import { Row } from "./Today";

/** Where a reminder's link lands (REQ-033): the occurrence with its one-tap actions. */
function OccurrenceView({ user, id }: { user: User; id: string }) {
  const occurrence = useQuery({ queryKey: ["today"], queryFn: async () => [await getOccurrence(id)] });
  if (occurrence.isError) return <p>This is not available.</p>;
  const row = occurrence.data?.[0];
  if (!row) return <p className="muted">Loading…</p>;
  return (
    <ul className="rows">
      <Row occurrence={row} zone={displayZone(user.timezone, user.household_timezone)} />
    </ul>
  );
}

export function OccurrencePage() {
  const { occurrenceId = "" } = useParams();
  return (
    <RequireUser>
      {(user) => (
        <Layout title="Reminder" user={user}>
          <OccurrenceView user={user} id={occurrenceId} />
        </Layout>
      )}
    </RequireUser>
  );
}
