import { test, expect } from '@playwright/test'

function randomBetween(min: number, max: number): number {
  return Math.floor(Math.random() * (max - min + 1)) + min
}

test('simulated shopping session', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('link', { name: 'ClickStream Shop' })).toBeVisible()
  await page.waitForTimeout(randomBetween(400, 800))

  await page.mouse.move(300, 200)
  await page.mouse.move(600, 350)

  await page.getByRole('link', { name: 'Xem sản phẩm' }).click()
  await expect(page.getByRole('heading', { name: 'Sản phẩm' })).toBeVisible()

  await page.locator('[data-track-id="product-card-iphone-15-pro"]').click()
  await expect(page.getByRole('heading', { name: 'iPhone 15 Pro' })).toBeVisible()

  await page.mouse.move(400, 300)
  await page.mouse.move(700, 420)
  await page.waitForTimeout(randomBetween(300, 600))

  await page.locator('[data-track-id="variant-256gb"]').click()
  await page.locator('[data-track-id="add-to-cart-button"]').click()

  await page.locator('[data-track-id="cart-button"]').click()
  await expect(page.getByRole('heading', { name: 'Giỏ hàng' })).toBeVisible()

  await page.locator('[data-track-id="checkout-button"]').click()
  await expect(page.getByRole('heading', { name: 'Thanh toán' })).toBeVisible()

  await page.locator('[data-track-id="checkout-submit"]').click()
  await expect(
    page.getByRole('heading', { name: /đã đặt hàng/i }),
  ).toBeVisible()
})
