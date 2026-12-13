import { describe, expect, it } from "vitest";

import { urlBase64ToBytes } from "../../../frontend/src/api/notifications";

describe("[REQ-020] VAPID key decoding", () => {
  it("turns an unpadded base64url key into bytes", () => {
    expect(Array.from(urlBase64ToBytes("AQID_-8"))).toEqual([1, 2, 3, 255, 239]);
    expect(urlBase64ToBytes("BOr").length).toBe(2);
  });
});
