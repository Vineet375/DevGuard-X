import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./e2e",
  timeout: 120000,
  use: {
    baseURL: "http://127.0.0.1:5173",
    channel: process.env.CI ? "chromium" : "chrome",
  },
  webServer: [
    {
      command: "npm run dev",
      url: "http://127.0.0.1:5173",
      reuseExistingServer: false,
    },
    {
      command:
        process.env.DEVGUARD_TEST_API ||
        (process.platform === "win32"
          ? "..\\.venv\\Scripts\\python.exe -m uvicorn app.main:app --app-dir ../backend"
          : "python -m uvicorn app.main:app --app-dir ../backend"),
      url: "http://127.0.0.1:8000/api/health",
      reuseExistingServer: false,
      env: {
        DEVGUARD_DATA: "../.data/e2e-" + Date.now(),
        DEVGUARD_API_KEY: "",
        DATABASE_URL: "",
        DEVGUARD_MODE: "local",
        CORS_ORIGINS: "",
      },
    },
  ],
});
