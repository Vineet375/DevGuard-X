import { defineConfig } from "@playwright/test";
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
        DATABASE_URL: "",
        DEVGUARD_DATA: "../.data/demo-check-" + Date.now(),
        DEVGUARD_API_KEY: "",
        CORS_ORIGINS: "http://127.0.0.1:15173",
      },
    },
  ],
});
