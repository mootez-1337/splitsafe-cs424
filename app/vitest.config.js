import { defineConfig } from 'vitest/config';

export default defineConfig({
  test: {
    testTimeout: 20000,
    coverage: {
      provider: 'v8',
      include: ['src/**/*.js'],
      exclude: ['src/server.js'],
      reporter: ['text', 'html', 'json-summary'],
      reportsDirectory: 'coverage',
      // NFR-17: at least 90% coverage of the balance and splitting code
      thresholds: { 'src/money.js': { lines: 90, branches: 90, functions: 90, statements: 90 } },
    },
  },
});
