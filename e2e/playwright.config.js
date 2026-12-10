import { defineConfig, devices } from "@playwright/test";

// Testi tecejo proti lokalnemu backendu in zgrajenemu frontendu.
// Baza mora biti prej pripravljena s seed.py.
const CI = Boolean(process.env.CI);

export default defineConfig({
  testDir: "./tests",
  fullyParallel: false,
  workers: 1,
  retries: 0,
  forbidOnly: CI,
  timeout: 60_000,
  expect: { timeout: 10_000 },
  reporter: CI ? [["list"], ["html", { open: "never" }], ["github"]] : [["list"], ["html", { open: "never" }]],
  use: {
    baseURL: "http://localhost:4173",
    trace: "retain-on-failure",
    video: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: [
    {
      command: "flask --app app:create_app run --port 5000",
      cwd: "../backend",
      url: "http://localhost:5000/health",
      reuseExistingServer: !CI,
      timeout: 60_000,
    },
    {
      command: "npm run build && npx vite preview --port 4173 --strictPort",
      cwd: "../frontend",
      url: "http://localhost:4173",
      reuseExistingServer: !CI,
      timeout: 120_000,
      env: { VITE_API_URL: "" },
    },
  ],
});
