import { createHash, randomBytes } from "node:crypto";
import { defineConfig } from "@playwright/test";
const key = process.env.DGX_TEST_KEY ?? randomBytes(32).toString("hex");
process.env.DGX_TEST_KEY = key;
export default defineConfig({
  testDir: "./demo-e2e",
  timeout: 110000,
  use: {
    baseURL: "http://127.0.0.1:15173",
    channel: process.env.CI ? "chromium" : "chrome",
  },
  webServer: [
    {
      command:
        "npm run build -- --outDir dist/demo-check && npm exec -- vite preview --host 127.0.0.1 --port 15173 --strictPort --outDir dist/demo-check",
      url: "http://127.0.0.1:15173",
      timeout: 120000,
      env: { VITE_API_BASE_URL: "http://127.0.0.1:18000" },
    },
    {
      command:
        (process.platform === "win32"
          ? "..\\.venv\\Scripts\\python.exe"
          : "python") +
        " -m uvicorn app.main:app --app-dir ../backend --port 18000",
      url: "http://127.0.0.1:18000/api/health",
      env: {
        DEVGUARD_MODE: "demo",
        DEVGUARD_OWNER_SHA256: createHash("sha256").update(key).digest("hex"),
        DEVGUARD_OWNER_EXPIRES: Math.floor(Date.now() / 1000 + 600).toString(),
        DATABASE_URL: "",
        DEVGUARD_DATA: "../.data/demo-check-" + Date.now(),
        DEVGUARD_API_KEY: "",
        CORS_ORIGINS: "http://127.0.0.1:15173",
      },
    },
  ],
});
