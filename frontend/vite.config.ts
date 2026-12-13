import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

import { serviceWorker } from "./sw/build";

export default defineConfig({
  // REQ-030: the service worker gives an installable app with an offline app shell (and browser push, REQ-020).
  plugins: [react(), serviceWorker()],
  build: { outDir: "dist", emptyOutDir: true },
  server: { proxy: { "/v1": "http://127.0.0.1:8000" } },
  test: {
    environment: "jsdom",
    include: ["../tests/unit/frontend/**/*.test.{ts,tsx}"],
    root: ".",
  },
});
