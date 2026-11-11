import { expect, test } from '@playwright/test'

async function startSession(page) {
  await page.goto('/')
  await expect(page.getByRole('heading', { name: /Review in rounds/ })).toBeVisible()
  await page.getByRole('button', { name: /Start review session/ }).click()
  await expect(page.getByRole('region', { name: 'Review session state' })).toBeVisible()
}

test('review pauses for clarification then returns source-linked clauses and obligations', async ({ page }) => {
  await startSession(page)
  await expect(page.getByText('awaiting_clarification', { exact: true })).toBeVisible()
  await expect(page.getByText(/2 ROUND TRIPS/)).toBeVisible()
  await page.getByRole('button', { name: /Submit clarifications and continue/ }).click()
  await expect(page.getByText('STRUCTURED REVIEW CONTEXT', { exact: true })).toBeVisible()
  await expect(page.getByText('Termination for convenience', { exact: true })).toBeVisible()
  await expect(page.getByText('OBL-401-B', { exact: true })).toBeVisible()
  await expect(page.locator('.review-limit')).toContainText('Counsel must independently review')
  await expect(page.getByText(/4 ROUND TRIPS/)).toBeVisible()
})

test('cancelled session is terminal and does not retrieve contract context', async ({ page }) => {
  await startSession(page)
  await page.getByRole('button', { name: 'Cancel session' }).click()
  await expect(page.locator('.status-chip').filter({ hasText: 'cancelled' })).toBeVisible()
  await expect(page.getByText('This session was cancelled before contract analysis.')).toBeVisible()
})

test('live MCP discovery, API Explorer, Swagger and seven-question topics work', async ({ page }) => {
  await page.goto('/capabilities')
  await expect(page.getByRole('heading', { name: 'Review capabilities' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'clause retrieval' })).toBeVisible()
  await page.goto('/api')
  await expect(page.getByText(/Contract Review Workflow Assistant API/i)).toBeVisible()
  await expect(page.getByText('/api/v1/requests/{request_id}/roundtrips').first()).toBeVisible()
  await page.goto('/docs/')
  await expect(page.locator('.swagger-ui .opblock').first()).toBeVisible()
  await page.goto('/quiz')
  await expect(page.locator('.quiz-question')).toHaveCount(7)
})

test('legal workspace authorization and responsive layouts remain bounded', async ({ page, request }) => {
  await page.goto('/')
  await page.getByLabel('Demo identity').selectOption('demo-analyst')
  await expect(page.getByLabel('Legal workspace').locator('option')).toHaveCount(1)
  const denied = await request.get('http://localhost:8007/api/v1/contracts?workspace_id=legal-west', {
    headers: { Authorization: 'Bearer demo-analyst' },
  })
  expect(denied.status()).toBe(403)
  for (const width of [1440, 390, 320]) {
    await page.setViewportSize({ width, height: 900 })
    for (const route of ['/', '/capabilities', '/history', '/knowledge/roundtrips', '/knowledge/state-machine', '/quiz', '/api']) {
      await page.goto(route)
      await expect(page.locator('h1').first()).toBeVisible()
      expect(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), `${route} overflows at ${width}px`).toBe(false)
    }
  }
  expect(await page.locator('.sidebar-bottom a').last().textContent()).toContain('Check My Understanding')
})
