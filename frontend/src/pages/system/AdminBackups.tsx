import { useQuery, useQueryClient } from "@tanstack/react-query";

import { backupFileUrl, formatBytes, listBackups, requestBackup } from "../../api/admin";
import { Feedback, useAction } from "../../components/account/useAction";
import { displayZone, formatDateTime } from "../../utils/datetime";
import { SystemLayout } from "./SystemLayout";

const KEY = ["admin", "backups"] as const;

/** REQ-028: nightly and on-request backups, kept for 30 days, downloadable here. */
export function AdminBackups() {
  const client = useQueryClient();
  const backups = useQuery({
    queryKey: KEY,
    queryFn: listBackups,
    refetchInterval: (query) =>
      query.state.data?.some((b) => b.status === "queued" || b.status === "running") ? 2000 : false,
  });
  const action = useAction();
  const backUpNow = () =>
    void action.run(async () => {
      await requestBackup();
      await client.invalidateQueries({ queryKey: KEY });
      return "Backup started.";
    });
  return (
    <SystemLayout title="backups">
      {(me) => {
        const zone = displayZone(me.timezone, me.household_timezone);
        return (
          <section className="stack" aria-label="Backups">
            <h2>Backups</h2>
            <p className="muted">A backup runs every night; backups older than 30 days are deleted.</p>
            <Feedback error={action.error} message={action.message} />
            <button type="button" onClick={backUpNow} disabled={action.busy}>
              Back up now
            </button>
            {backups.data?.length === 0 && <p className="muted">No backups yet.</p>}
            <ul className="rows">
              {backups.data?.map((backup) => (
                <li key={backup.id}>
                  <span>
                    {formatDateTime(backup.created_at, zone)} · {backup.trigger} · {backup.status}
                    {backup.size_bytes !== null && (
                      <span className="muted"> · {formatBytes(backup.size_bytes)}</span>
                    )}
                    {backup.error && <span className="error"> · {backup.error}</span>}
                  </span>
                  {backup.status === "done" && <a href={backupFileUrl(backup.id)}>Download</a>}
                </li>
              ))}
            </ul>
          </section>
        );
      }}
    </SystemLayout>
  );
}
