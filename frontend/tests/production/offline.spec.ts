import { expect, test } from '@playwright/test';

test('built app works on CPU with browser and backend external network denied', async ({ page, context }) => {
  const external: string[] = [];
  await context.route('**/*', route => {
    const url = new URL(route.request().url());
    if (url.hostname === '127.0.0.1' || url.hostname === 'localhost') return route.continue();
    external.push(url.origin); return route.abort('internetdisconnected');
  });
  await page.goto('/workspace');
  await expect(page.getByText('Model sẵn sàng', { exact: true })).toBeVisible();
  await page.getByLabel('Thử với ví dụ').selectOption('contact');
  await page.getByRole('button', { name: 'Phát hiện thông tin', exact: true }).click();
  await expect(page.getByRole('textbox', { name: 'Bản đã che', exact: true })).toHaveValue(/\[PERSON_1\].*\[EMAIL_1\]/);
  await page.getByRole('link', { name: 'Cách hoạt động & đánh giá', exact: true }).click();
  const evaluationResponse = await page.request.get('/api/v1/evaluation');
  const expectedNerF1 = new Intl.NumberFormat('vi-VN', { style: 'percent', minimumFractionDigits: 2, maximumFractionDigits: 2 }).format((await evaluationResponse.json()).metrics.results.ner.micro.f1);
  await expect(page.getByText(expectedNerF1, { exact: true }).first()).toBeVisible();
  const image = page.getByAltText('Biểu đồ training loss và validation F1; đường nét đứt đánh dấu epoch tốt nhất');
  await image.scrollIntoViewIfNeeded();
  await expect(image).toHaveJSProperty('complete', true);
  expect(await image.evaluate(element => (element as HTMLImageElement).naturalWidth)).toBeGreaterThan(0);
  await page.reload();
  await expect(page.getByRole('heading', { name: 'Ba cách phát hiện, ba kết quả khác nhau' })).toBeVisible();
  expect(await page.evaluate(() => ({ local: localStorage.length, session: sessionStorage.length }))).toEqual({ local: 0, session: 0 });
  expect(external).toEqual([]);
});
