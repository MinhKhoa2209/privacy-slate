import { expect, test } from '@playwright/test';
import { readFile } from 'node:fs/promises';

test('real checkpoint: analyze, select occurrence, preview, copy, download, navigate and reset', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto('/workspace');
  await expect(page.getByText('Model sẵn sàng', { exact: true })).toBeVisible();
  const text = '😀 Contact Alice Smith at alice@example.com. Alice Smith can also reply to alice@example.com.\nCall +1 202-555-0147.';
  await page.getByRole('textbox', { name: 'Văn bản gốc', exact: true }).fill(text);
  await page.getByRole('button', { name: 'Phát hiện thông tin', exact: true }).click();
  const output = page.getByRole('textbox', { name: 'Bản đã che', exact: true });
  await expect(output).toBeVisible();
  await expect(output).toHaveValue(/\[EMAIL_1\]/);
  const marks = page.locator('mark');
  expect(await marks.filter({ hasText: 'alice@example.com' }).count()).toBe(2);
  await page.getByRole('button', { name: '2 lần', exact: true }).last().click();
  await page.getByRole('checkbox', { name: 'Che alice@example.com, lần 2', exact: true }).uncheck();
  await expect(output).toHaveValue(/alice@example\.com/);
  const masked = await output.inputValue();
  expect(masked.startsWith('😀')).toBe(true);
  expect(masked.includes('\n')).toBe(true);
  await page.getByRole('button', { name: 'Sao chép bản đã che', exact: true }).click();
  await expect(page.getByRole('status').filter({ hasText: 'Đã sao chép' })).toBeVisible();
  // Windows native clipboard normalizes LF to CRLF. The app passes the exact
  // output string to writeText (also verified by the unit test).
  const clipboard = await page.evaluate(() => navigator.clipboard.readText());
  expect(clipboard.replace(/\r\n/g, '\n')).toBe(masked.replace(/\r\n/g, '\n'));
  const downloadPromise = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Tải TXT', exact: true }).click();
  const download = await downloadPromise;
  expect(await readFile((await download.path())!, 'utf8')).toBe(masked);
  await page.getByRole('link', { name: 'Cách hoạt động & đánh giá', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Ba cách phát hiện, ba kết quả khác nhau' })).toBeVisible();
  const evaluationResponse = await page.request.get('/api/v1/evaluation');
  const expectedNerF1 = new Intl.NumberFormat('vi-VN', { style: 'percent', minimumFractionDigits: 2, maximumFractionDigits: 2 }).format((await evaluationResponse.json()).metrics.results.ner.micro.f1);
  await expect(page.getByText(expectedNerF1, { exact: true }).first()).toBeVisible();
  await page.getByRole('link', { name: 'Workspace', exact: true }).click();
  await expect(output).toHaveValue(masked);
  await page.getByRole('button', { name: 'Chỉnh sửa', exact: true }).click();
  await page.getByRole('textbox', { name: 'Văn bản gốc', exact: true }).fill('Changed content');
  await expect(output).not.toBeVisible();
  await expect(page.getByRole('button', { name: 'Sao chép bản đã che', exact: true })).toBeDisabled();
  await page.getByRole('button', { name: 'Xóa', exact: true }).click();
  await expect(page.getByRole('textbox', { name: 'Văn bản gốc', exact: true })).toHaveValue('');
  expect(errors).toEqual([]);
});

test('limits, empty text, no entities and manual clipboard fallback', async ({ page }) => {
  await page.goto('/workspace');
  const input = page.getByRole('textbox', { name: 'Văn bản gốc', exact: true });
  const detect = page.getByRole('button', { name: 'Phát hiện thông tin', exact: true });
  await input.fill('   '); await expect(detect).toBeDisabled();
  await input.fill('a'.repeat(10001)); await expect(detect).toBeDisabled();
  await expect(page.getByRole('alert').filter({ hasText: 'vượt giới hạn' })).toBeVisible();
  await input.fill('The weather is nice.'); await expect(detect).toBeEnabled();
  await detect.click();
  await expect(page.getByRole('textbox', { name: 'Bản đã che', exact: true })).toHaveValue('The weather is nice.');
  await expect(page.getByRole('status').filter({ hasText: 'Không phát hiện' })).toBeVisible();
  await page.evaluate(() => Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: async () => { throw new Error('denied'); } } }));
  await page.getByRole('button', { name: 'Sao chép bản đã che', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Chọn bản xem trước để sao chép thủ công' })).toBeVisible();
});

test('503 model unavailable is explicit and never falls back', async ({ page }) => {
  await page.route('**/api/v1/health', route => route.fulfill({ status: 503, contentType: 'application/json', body: JSON.stringify({ ready: false, engine_version: null, reason: 'CHECKPOINT_NOT_FOUND' }) }));
  let analysisCalls = 0;
  page.on('request', request => { if (request.url().endsWith('/analyze')) analysisCalls++; });
  await page.goto('/workspace');
  await page.getByRole('textbox', { name: 'Văn bản gốc', exact: true }).fill('Alice at a@example.com');
  await expect(page.getByRole('alert').filter({ hasText: 'Model NER chưa sẵn sàng' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Phát hiện thông tin', exact: true })).toBeDisabled();
  expect(analysisCalls).toBe(0);
});

test('input edits during inference discard the old response', async ({ page }) => {
  let release!: () => void; const gate = new Promise<void>(resolve => { release = resolve; });
  await page.route('**/api/v1/analyze', async route => { const response = await route.fetch(); await gate; try { await route.fulfill({ response }); } catch { /* browser aborted request as intended */ } });
  await page.goto('/workspace');
  await expect(page.getByText('Model sẵn sàng', { exact: true })).toBeVisible();
  const input = page.getByRole('textbox', { name: 'Văn bản gốc', exact: true });
  await input.fill('Alice at alice@example.com');
  await page.getByRole('button', { name: 'Phát hiện thông tin', exact: true }).click();
  await input.fill('A new document'); release();
  await expect(input).toHaveValue('A new document');
  await expect(page.getByRole('textbox', { name: 'Bản đã che', exact: true })).not.toBeVisible();
  await expect(page.getByRole('button', { name: 'Sao chép bản đã che', exact: true })).toBeDisabled();
});

test('responsive and keyboard flow on a phone viewport', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/workspace');
  await expect(page.getByText('Model sẵn sàng', { exact: true })).toHaveCount(1);
  await page.getByLabel('Thử với ví dụ').selectOption('unicode');
  await page.getByRole('button', { name: 'Phát hiện thông tin', exact: true }).click();
  await expect(page.getByRole('textbox', { name: 'Bản đã che', exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  const review = await page.getByRole('heading', { name: 'Thông tin được phát hiện', exact: true }).boundingBox();
  const output = await page.getByRole('heading', { name: 'Bản xem trước', exact: true }).boundingBox();
  expect(review!.y).toBeLessThan(output!.y);
  await page.getByRole('link', { name: 'Cách hoạt động & đánh giá', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Ba cách phát hiện, ba kết quả khác nhau' })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});

test('CRLF supplied through an example stays exact in API and TXT; existing placeholders do not collide', async ({ page }) => {
  const original = '😀 [EMAIL_1]\r\nContact alice@example.com.\r\n';
  await page.route('**/api/v1/examples', route => route.fulfill({ contentType: 'application/json', body: JSON.stringify([{ id: 'crlf', text: original, purpose: 'Synthetic CRLF fixture' }]) }));
  await page.goto('/workspace');
  await page.getByLabel('Thử với ví dụ').selectOption('crlf');
  const requestPromise = page.waitForRequest(request => request.url().endsWith('/analyze'));
  await page.getByRole('button', { name: 'Phát hiện thông tin', exact: true }).click();
  expect((await requestPromise).postDataJSON().text).toBe(original);
  await expect(page.getByRole('textbox', { name: 'Bản đã che', exact: true })).toHaveValue(/\[EMAIL_2\]/);
  const downloadPromise = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Tải TXT', exact: true }).click();
  const download = await downloadPromise;
  const result = await readFile((await download.path())!, 'utf8');
  expect(result).toBe('😀 [EMAIL_1]\r\nContact [EMAIL_2].\r\n');
});

test('request failure keeps input and evaluation without artifacts does not invent scores', async ({ page }) => {
  await page.route('**/api/v1/analyze', route => route.fulfill({ status: 500, contentType: 'application/json', body: JSON.stringify({ error: { code: 'INTERNAL_ERROR' } }) }));
  await page.goto('/workspace');
  await expect(page.getByText('Model sẵn sàng', { exact: true })).toBeVisible();
  const input = page.getByRole('textbox', { name: 'Văn bản gốc', exact: true });
  await input.fill('alice@example.com');
  await page.getByRole('button', { name: 'Phát hiện thông tin', exact: true }).click();
  await expect(page.getByRole('alert')).toContainText('Không thể hoàn tất');
  await expect(input).toHaveValue('alice@example.com');
  await expect(page.getByRole('button', { name: 'Sao chép bản đã che', exact: true })).toBeDisabled();
  await page.route('**/api/v1/evaluation', route => route.fulfill({ contentType: 'application/json', body: JSON.stringify({ status: 'not_evaluated', metrics: null, training: null, dataset_audit: null, dataset_manifest: null, error_examples: null }) }));
  await page.getByRole('link', { name: 'Cách hoạt động & đánh giá', exact: true }).click();
  await expect(page.getByText('Chưa có báo cáo đánh giá. Không hiển thị điểm thay thế.')).toBeVisible();
  await expect(page.getByText('94,18%', { exact: true })).toHaveCount(0);
});

test('capture desktop and mobile layouts with real synthetic demo data', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 1080 });
  await page.goto('/workspace');
  await expect(page.getByText('Model sẵn sàng', { exact: true })).toBeVisible();
  await page.screenshot({ path: '../reports/screenshots/workspace-empty.png', fullPage: true });
  await page.getByLabel('Thử với ví dụ').selectOption('contact');
  await page.getByRole('button', { name: 'Phát hiện thông tin', exact: true }).click();
  await expect(page.getByRole('textbox', { name: 'Bản đã che', exact: true })).toBeVisible();
  await page.screenshot({ path: '../reports/screenshots/workspace-desktop.png', fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.screenshot({ path: '../reports/screenshots/workspace-mobile.png', fullPage: true });
  await page.setViewportSize({ width: 1440, height: 1080 });
  await page.getByRole('link', { name: 'Cách hoạt động & đánh giá', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Ba cách phát hiện, ba kết quả khác nhau' })).toBeVisible();
  const figure = page.getByAltText('Biểu đồ training loss và validation F1; đường nét đứt đánh dấu epoch tốt nhất');
  const report = await (await page.request.get('/api/v1/evaluation')).json();
  expect(report.status, JSON.stringify(report.provenance)).toBe('evaluated');
  expect(report.training).not.toBeNull();
  await figure.scrollIntoViewIfNeeded();
  await expect(figure).toHaveJSProperty('complete', true);
  expect(await figure.evaluate(image => (image as HTMLImageElement).naturalWidth)).toBeGreaterThan(0);
  await page.evaluate(() => scrollTo(0, 0));
  await page.screenshot({ path: '../reports/screenshots/evaluation-desktop.png', fullPage: true });
});

test('keyboard activates detection and toggles the selected entity', async ({ page }) => {
  await page.goto('/workspace');
  await expect(page.getByText('Model sẵn sàng', { exact: true })).toBeVisible();
  await page.keyboard.press('Tab');
  await expect(page.getByRole('link', { name: 'Đến nội dung chính' })).toBeFocused();
  await page.keyboard.press('Enter');
  const input = page.getByRole('textbox', { name: 'Văn bản gốc', exact: true });
  await input.focus(); await page.keyboard.type('a@example.com');
  const detect = page.getByRole('button', { name: 'Phát hiện thông tin', exact: true });
  await detect.focus(); await page.keyboard.press('Enter');
  const checkbox = page.getByRole('checkbox', { name: 'Che tất cả a@example.com', exact: true });
  await expect(checkbox).toBeVisible();
  await checkbox.focus(); await page.keyboard.press('Space');
  await expect(checkbox).not.toBeChecked();
  await expect(page.getByRole('textbox', { name: 'Bản đã che', exact: true })).toHaveValue('a@example.com');
});
