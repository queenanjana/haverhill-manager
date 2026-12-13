import { mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

import { describe, expect, it } from "vitest";

import { precacheList } from "../../../frontend/sw/build";

describe("[REQ-030] offline app shell", () => {
  it("precaches the app's files with content hashes, but not the worker or other files", () => {
    const dist = mkdtempSync(join(tmpdir(), "hvh-dist-"));
    mkdirSync(join(dist, "assets"));
    writeFileSync(join(dist, "index.html"), "<html></html>");
    writeFileSync(join(dist, "assets", "app.js"), "console.log(1)");
    writeFileSync(join(dist, "sw.js"), "self");
    writeFileSync(join(dist, "notes.txt"), "not served");
    const list = precacheList(dist);
    expect(list.map((entry) => entry.url)).toEqual(["/assets/app.js", "/index.html"]);
    expect(list[0]?.revision).toMatch(/^[0-9a-f]{16}$/);
    writeFileSync(join(dist, "index.html"), "<html>changed</html>");
    expect(precacheList(dist)[1]?.revision).not.toBe(list[1]?.revision);
  });
});
