import { chromium } from 'playwright'
import { mkdir } from 'node:fs/promises'
import { resolve } from 'node:path'

const base = process.env.WORKBENCH_URL ?? 'http://localhost:5180'
const output = resolve('../docs/screenshots')
await mkdir(output, { recursive: true })
const browser = await chromium.launch({ headless: true })
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1, reducedMotion: 'reduce' })
const failures = []
page.on('pageerror', (error) => failures.push(error.message))

async function capture(route, file, fullPage = true) {
  if (route) await page.goto(`${base}${route}`, { waitUntil: 'networkidle' })
  await page.locator('h1').first().waitFor()
  const style = fullPage ? await page.addStyleTag({ content: '.topbar{position:static!important;backdrop-filter:none!important}' }) : null
  await page.screenshot({ path: resolve(output, file), fullPage, animations: 'disabled' })
  if (style) await style.evaluate((element) => element.remove())
  console.log(`Captured ${file}`)
}

try {
  await capture('/', '01-review-workspace.png')
  await page.getByRole('button', { name: /Start review session/ }).click()
  await page.getByRole('region', { name: 'Review session state' }).waitFor()
  await capture(null, '02-clarification-turn.png')
  await page.getByRole('button', { name: /Submit clarifications and continue/ }).click()
  await page.getByText('Termination for convenience', { exact: true }).waitFor()
  await capture(null, '03-structured-review.png')
  await page.locator('summary').filter({ hasText: 'Persisted round-trip transcript' }).click()
  await capture(null, '04-roundtrip-transcript.png')
  await capture('/capabilities', '05-live-mcp-capabilities.png')
  await capture('/knowledge/roundtrips', '06-multi-round-trip-learning.png')
  await capture('/knowledge/state-machine', '07-state-machine-learning.png')
  await capture('/knowledge/context', '08-context-retrieval-learning.png')
  await capture('/knowledge/obligations', '09-obligations-learning.png')
  await capture('/quiz', '10-check-understanding.png')
  await capture('/api', '11-api-explorer.png')
  await page.goto(`${base}/docs/`, { waitUntil: 'networkidle' })
  await page.locator('.swagger-ui .opblock').first().waitFor()
  await page.screenshot({ path: resolve(output, '12-swagger.png'), fullPage: true, animations: 'disabled' })
  await page.goto(`${base}/`, { waitUntil: 'networkidle' })
  await page.getByLabel('Demo identity').selectOption('demo-admin')
  await page.getByRole('link', { name: 'Capability policy' }).waitFor()
  await capture('/admin', '13-capability-policy.png')
  await capture('/history', '14-review-history.png')
  await page.goto(`${base}/`, { waitUntil: 'networkidle' })
  await page.getByRole('button', { name: /Start review session/ }).click()
  await page.getByRole('region', { name: 'Review session state' }).waitFor()
  await page.getByRole('button', { name: 'Cancel session' }).click()
  await capture(null, '15-cancelled-session.png')
  await page.setViewportSize({ width: 390, height: 844 })
  await capture('/', '16-contract-mobile.png')
  if (failures.length) throw new Error(`Browser errors: ${failures.join('; ')}`)
} finally {
  await browser.close()
}
