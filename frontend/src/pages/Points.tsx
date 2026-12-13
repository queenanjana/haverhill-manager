import { useQuery } from "@tanstack/react-query";

import { listBalances, listEntries } from "../api/points";
import { Layout } from "../components/Layout";
import { BalanceList, LedgerList } from "../components/points/PointsViews";
import { RequireUser } from "../components/RequireUser";
import { displayZone } from "../utils/datetime";

/** REQ-039: a member's balance and history (and the members they watch); parents see everyone. */
export function Points() {
  const balances = useQuery({ queryKey: ["points", "balances"], queryFn: listBalances });
  const entries = useQuery({ queryKey: ["points", "entries", ""], queryFn: () => listEntries() });
  const names = new Map((balances.data ?? []).map((b) => [b.member_id, b.display_name]));
  return (
    <RequireUser>
      {(user) => (
        <Layout title="Points" user={user}>
          <BalanceList balances={balances.data ?? []} />
          <h2>History</h2>
          <LedgerList
            entries={entries.data ?? []}
            zone={displayZone(user.timezone, user.household_timezone)}
            names={names.size > 1 ? names : undefined}
          />
        </Layout>
      )}
    </RequireUser>
  );
}
