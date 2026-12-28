import { defineConfig } from '@playwright/test'

/** Prüft die fertig gepackte App. Der Pfad zum Programm steht in PAKET. */
export default defineConfig({ testDir: 'tests/paket', timeout: 60_000, workers: 1, reporter: 'list', use: { actionTimeout: 10_000 } })
