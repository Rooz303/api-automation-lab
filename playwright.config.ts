import { defineConfig } from '@playwright/test';

const baseURL = process.env.BASE_URL;
if (!baseURL) throw new Error('BASE_URL is not set. Run: export BASE_URL=$(make url)');

export default defineConfig({
  testDir: './tests/playwright',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: [
    ['list'],
    ['junit', { outputFile: 'reports/playwright-junit.xml' }],
    ['html', { outputFolder: 'reports/playwright-report', open: 'never' }],
  ],
  use: {
    // The trailing slash matters: the URL has a stage path (/Prod)
    baseURL: baseURL.replace(/\/?$/, '/'),
    extraHTTPHeaders: { Accept: 'application/json' },
  },
});