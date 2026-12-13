import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { listDeliveries } from "../../api/admin";
import { displayZone, formatDateTime } from "../../utils/datetime";
import { SystemLayout } from "./SystemLayout";

const STATUSES = ["failed", "sent", "queued", "held", "cancelled", ""] as const;

/** REQ-029: the delivery log, failed deliveries first with the provider's error. */
export function AdminDeliveries() {
  const [status, setStatus] = useState<string>("failed");
  const rows = useQuery({ queryKey: ["admin", "deliveries", status], queryFn: () => listDeliveries(status) });
  return (
    <SystemLayout title="deliveries">
      {(me) => {
        const zone = displayZone(me.timezone, me.household_timezone);
        return (
          <section className="stack" aria-label="Deliveries">
            <h2>Reminder deliveries</h2>
            <label>
              Show
              <select value={status} onChange={(e) => setStatus(e.target.value)}>
                {STATUSES.map((value) => (
                  <option key={value} value={value}>
                    {value || "everything"}
                  </option>
                ))}
              </select>
            </label>
            {rows.data?.length === 0 && <p className="muted">No deliveries to show.</p>}
            <ul className="rows">
              {rows.data?.map((row) => (
                <li key={row.id}>
                  <span>
                    {row.title} · {row.channel} · {row.status}
                    <span className="muted">
                      {" "}
                      · {formatDateTime(row.sent_at ?? row.send_at, zone)} · try {row.attempt}
                    </span>
                    {row.error && <span className="error"> · {row.error}</span>}
                  </span>
                </li>
              ))}
            </ul>
          </section>
        );
      }}
    </SystemLayout>
  );
}
