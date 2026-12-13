import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { listTrustedDevices, removeTrustedDevice } from "../../api/account";
import { formatDate } from "../../utils/datetime";

const KEY = ["trusted-devices"] as const;

/** Devices that skip the sign-in code (REQ-004), which the user can forget. */
export function TrustedDevices({ zone }: { zone: string }) {
  const client = useQueryClient();
  const devices = useQuery({ queryKey: KEY, queryFn: listTrustedDevices });
  const remove = useMutation({
    mutationFn: removeTrustedDevice,
    onSuccess: () => client.invalidateQueries({ queryKey: KEY }),
  });
  return (
    <section className="stack" aria-label="Trusted devices">
      <h2>Trusted devices</h2>
      {devices.data?.length === 0 && <p className="muted">No trusted devices.</p>}
      <ul className="rows">
        {devices.data?.map((device) => (
          <li key={device.id}>
            <span>
              {device.current ? "This device" : device.label || "Unnamed device"}
              <span className="muted"> · until {formatDate(device.expires_at, zone)}</span>
            </span>
            <button type="button" className="link" onClick={() => remove.mutate(device.id)}>
              Forget
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
