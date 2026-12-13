// Builds the service worker (sw/sw.ts) into dist/sw.js after the app, with the list of files to precache
// (REQ-030). A small replacement for vite-plugin-pwa, whose build-time file matcher pulled in vulnerable packages.
import { createHash } from "node:crypto";
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative } from "node:path";

import { build, type Plugin } from "vite";

const PRECACHE = /\.(js|css|html|svg|png|webmanifest)$/;

function files(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? files(path) : [path];
  });
}

/** Every app file except the worker itself, each with a content hash so changed files are fetched again. */
export function precacheList(dist: string): { url: string; revision: string }[] {
  return files(dist)
    .filter((path) => PRECACHE.test(path) && !path.endsWith("sw.js"))
    .map((path) => ({
      url: `/${relative(dist, path).split("\\").join("/")}`,
      revision: createHash("sha256").update(readFileSync(path)).digest("hex").slice(0, 16),
    }))
    .sort((a, b) => a.url.localeCompare(b.url));
}

/** Builds dist/sw.js as one self-contained classic script, as service workers need. */
export async function buildWorker(dist: string): Promise<void> {
  await build({
    configFile: false,
    logLevel: "warn",
    // Library mode leaves `process.env.NODE_ENV` in Workbox's code, and a worker has no `process`.
    define: {
      "self.__WB_MANIFEST": JSON.stringify(precacheList(dist)),
      "process.env.NODE_ENV": JSON.stringify("production"),
    },
    build: {
      outDir: dist,
      emptyOutDir: false,
      copyPublicDir: false,
      lib: {
        entry: join(import.meta.dirname, "sw.ts"),
        formats: ["iife"],
        name: "sw",
        fileName: () => "sw.js",
      },
    },
  });
}

export function serviceWorker(): Plugin {
  let dist = "dist";
  return {
    name: "haverhill-service-worker",
    apply: "build",
    configResolved(config) {
      dist = join(config.root, config.build.outDir);
    },
    async closeBundle() {
      await buildWorker(dist);
    },
  };
}
