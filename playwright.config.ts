import { defineConfig } from '@playwright/test'

export default defineConfig({ testDir: 'tests/app', timeout: 60_000, workers: 1, reporter: 'list', use: { actionTimeout: 8_000 } })
