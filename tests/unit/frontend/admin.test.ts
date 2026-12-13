import { describe, expect, it } from "vitest";

import { backupFileUrl, formatBytes, settingsSchema } from "../../../frontend/src/api/admin";

describe("[REQ-028] backups", () => {
  it("formats sizes in metric units", () => {
    expect(formatBytes(null)).toBe("");
    expect(formatBytes(512)).toBe("512 B");
    expect(formatBytes(1536)).toBe("1.5 KB");
    expect(formatBytes(2_500_000)).toBe("2.5 MB");
  });
  it("links to the download", () => {
    expect(backupFileUrl("a b")).toBe("/v1/admin/backups/a%20b/file");
  });
});

describe("[REQ-026] settings", () => {
  it("accepts the settings shape and rejects an unknown SMS provider", () => {
    const body = {
      household_name: "Home",
      household_timezone: "America/Edmonton",
      trusted_device_days: 30,
      sms_provider: "none",
      default_channels: ["email"],
      backup_time: "03:00",
      email: { configured: true, from_address: "h@example.com" },
      sms: { configured: false, provider: "none", from_number_hint: null },
      telegram: { configured: false, bot_username: null },
      ntfy: { configured: true },
      push: { configured: false },
      allowed_networks: ["192.168.1.0/24"],
    };
    expect(settingsSchema.parse(body).backup_time).toBe("03:00");
    expect(settingsSchema.safeParse({ ...body, sms_provider: "pigeon" }).success).toBe(false);
  });
});
