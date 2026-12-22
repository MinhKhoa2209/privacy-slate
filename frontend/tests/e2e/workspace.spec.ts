import { expect, test, type Page } from '@playwright/test';
import { readFile } from 'node:fs/promises';
import AxeBuilder from '@axe-core/playwright';

const vi = 'Họ và tên: Trần Thị Bích Ngọc\nSố CCCD: 079203001234\nĐiện thoại: 0912 345 678\n😀 Email: ngoc.tran@gmail.com\r\nGhi chú: mã đơn hàng 0981234567 không phải số điện thoại.';

async function analyze(page: Page, text: string) {
  await page.goto('/workspace');
  await expect(page.getByText('Model sẵn sàng', { exact: true })).toBeVisible();
  await page.getByRole('textbox', { name: 'Văn bản cần kiểm tra' }).fill(text);
  await page.getByRole('button', { name: 'Phát hiện', exact: true }).click();
  await expect(page.getByTestId('document-view')).toBeVisible();
}

test('Vietnamese review: marks, keyboard, masked view, copy, download, manual mark, sensitivity, reset', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', e => errors.push(e.message));
  await analyze(page, vi);
  const view = page.getByTestId('document-view');
  await expect(view.locator('mark[data-label=PERSON]')).toHaveText(/Trần Thị Bích Ngọc/);
  await expect(view.locator('mark[data-label=NATIONAL_ID]')).toHaveText(/079203001234/);
  await expect(view.locator('mark[data-label=PHONE]')).toHaveCount(1);  // the order number stays unmarked
  await expect(page.getByRole('heading', { name: /4 vùng/ })).toBeVisible();

  // keyboard: second span (CCCD) becomes active, Space keeps it, the masked view shows it in clear
  await view.focus(); await page.keyboard.press('j'); await page.keyboard.press('Space');
  await expect(page.getByRole('heading', { name: /đang che 3/ })).toBeVisible();
  await page.getByRole('tab', { name: 'Đã che' }).click();
  const masked = page.getByTestId('masked-view');
  await expect(masked).toContainText('[PERSON_1]');
  await expect(masked).toContainText('079203001234');
  const text = await masked.textContent();
  expect(text?.startsWith('Họ và tên: [PERSON_1]')).toBe(true);
  expect(text).toContain('😀 Email: [EMAIL_1]\n');  // a textarea stores line breaks as LF

  await page.getByRole('button', { name: 'Sao chép bản đã che' }).click();
  await expect(page.getByRole('status').filter({ hasText: 'Đã sao chép' })).toBeVisible();
  const clipboard = await page.evaluate(() => navigator.clipboard.readText());
  expect(clipboard.replace(/\r\n/g, '\n')).toBe(text!.replace(/\r\n/g, '\n'));
  const download = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Tải .txt' }).click();
  const file = await download;
  expect(file.suggestedFilename()).toBe('van-ban-da-che.txt');
  expect((await readFile(await file.path())).toString('utf8')).toBe(text);

  // manual mark of "Ghi chú" survives a change of sensitivity
  await page.getByRole('tab', { name: 'Gốc' }).click();
  await view.evaluate(el => {
    const node = [...el.childNodes].find(n => n.nodeType === 3 && n.textContent!.includes('Ghi chú'))!;
    const start = node.textContent!.indexOf('Ghi chú'); const range = document.createRange();
    range.setStart(node, start); range.setEnd(node, start + 7);
    const sel = window.getSelection()!; sel.removeAllRanges(); sel.addRange(range);
  });
  await view.focus(); await page.keyboard.press('m');
  await page.getByRole('group', { name: 'Đánh dấu đoạn đã chọn' }).getByRole('button', { name: 'Tên người' }).click();
  await expect(view.locator('mark', { hasText: 'Ghi chú' })).toBeVisible();
  await page.getByRole('button', { name: 'Che đủ nhất' }).click();
  await expect(page.getByRole('button', { name: 'Che đủ nhất' })).toHaveAttribute('aria-pressed', 'true');
  await expect(view.locator('mark', { hasText: 'Ghi chú' })).toBeVisible();
  await expect(page.getByRole('heading', { name: /5 vùng/ })).toBeVisible();

  await page.getByRole('button', { name: 'Xóa phiên' }).click();
  await expect(page.getByRole('textbox', { name: 'Văn bản cần kiểm tra' })).toHaveValue('');
  await expect(page.getByText('Đã xóa tài liệu và kết quả khỏi phiên này.')).toBeVisible();
  expect(errors).toEqual([]);
});

test('English text still works and nothing found is not presented as safe', async ({ page }) => {
  await analyze(page, 'Please contact Alice Smith at alice@example.com or call +1 202-555-0147.');
  await expect(page.getByTestId('document-view').locator('mark')).toHaveCount(3);
  await analyze(page, 'The weather is nice today.');
  await expect(page.getByRole('status').filter({ hasText: 'Không thấy loại thông tin được hỗ trợ' })).toBeVisible();
});

test('uploads: DOCX and PDF are checked before analysis; locked PDF explains the problem', async ({ page }) => {
  await page.goto('/workspace');
  const pick = async (name: string) => {
    const chooser = page.waitForEvent('filechooser');
    await page.getByRole('button', { name: 'Tải tệp' }).click();
    await (await chooser).setFiles(`../backend/tests/fixtures/documents/${name}`);
  };
  await pick('sample.pdf');
  await expect(page.getByRole('list', { name: 'Các bước xử lý tệp' })).toBeVisible();
  await expect(page.getByText('Tệp gốc không bị sửa.', { exact: false }).first()).toBeVisible();
  await page.getByRole('button', { name: 'Phân tích' }).click();
  await expect(page.getByTestId('document-view').getByText('Trang 1')).toBeVisible();
  await expect(page.getByTestId('document-view').locator('mark[data-label=NATIONAL_ID]')).toHaveText(/079203001234/);
  await page.getByRole('tab', { name: 'Đã che' }).click();
  await expect(page.getByTestId('masked-view')).not.toContainText('Nguyễn Văn An');
  const download = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Tải .txt' }).click();
  expect((await download).suggestedFilename()).toBe('sample-da-che.txt');
  const pdfOut = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Tải PDF đã che (dạng ảnh)' }).click();
  const pdfFile = await (await pdfOut).path();
  expect((await readFile(pdfFile)).subarray(0, 5).toString()).toBe('%PDF-');
  await pick('sample.docx');
  await page.getByRole('button', { name: 'Phân tích' }).click();
  await expect(page.getByTestId('document-view').getByText('Hợp đồng dịch vụ')).toBeVisible();
  await expect(page.getByTestId('document-view').locator('mark[data-label=PERSON]')).toHaveCount(2);
  const docxOut = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Tải .docx đã che (giữ định dạng)' }).click();
  const docx = await docxOut;
  expect(docx.suggestedFilename()).toBe('sample-da-che.docx');
  expect((await readFile(await docx.path())).subarray(0, 2).toString()).toBe('PK');
  await pick('locked.pdf');
  await expect(page.getByRole('status').filter({ hasText: 'Tệp có mật khẩu' })).toBeVisible();
});

test('evaluation shows the current report per language and the v2/v3 history', async ({ page }) => {
  await page.goto('/evaluation');
  await expect(page.getByText(/Báo cáo khớp với hệ thống đang chạy/)).toBeVisible();
  await page.getByRole('tab', { name: 'Tiếng Việt · test v2' }).click();
  await expect(page.getByRole('rowheader', { name: 'CCCD/CMND' })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'So sánh v2 và v3' })).toBeVisible();
  await expect(page.locator('body')).not.toContainText(/undefined|NaN/);
});

test('accessibility: no serious or critical axe violations on the main screens', async ({ page }) => {
  const check = async (where: string) => {
    const result = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']).analyze();
    const bad = result.violations.filter(v => v.impact === 'serious' || v.impact === 'critical');
    expect(bad.map(v => `${where}: ${v.id} (${v.nodes.length}) ${v.nodes[0]?.target}`)).toEqual([]);
  };
  await page.goto('/workspace');
  await expect(page.getByText('Model sẵn sàng', { exact: true })).toBeVisible();
  await check('empty workspace');
  await analyze(page, vi);
  await check('review');
  await page.getByRole('tab', { name: 'Đã che' }).click();
  await check('masked view');
  await page.setViewportSize({ width: 390, height: 844 });
  await check('mobile review');
  await page.goto('/evaluation');
  await expect(page.locator('.badge').first()).toBeVisible();
  await check('evaluation');
});

test('mobile: the inspector is a bottom sheet that opens on demand', async ({ page }) => {
  await analyze(page, vi);
  await page.setViewportSize({ width: 390, height: 844 });
  const toggle = page.getByRole('button', { name: 'Mở danh sách vùng' });
  await expect(toggle).toHaveAttribute('aria-expanded', 'false');
  await expect(page.getByRole('button', { name: 'Sao chép bản đã che' })).toBeInViewport();
  await toggle.click();
  await expect(page.getByRole('button', { name: 'Thu gọn danh sách' })).toHaveAttribute('aria-expanded', 'true');
  await expect(page.getByRole('region', { name: 'Tên người' })).toBeVisible();
});

test('screenshots for the report', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto('/workspace');
  await expect(page.getByText('Model sẵn sàng', { exact: true })).toBeVisible();
  await page.screenshot({ path: '../reports/screenshots/workspace-empty.png' });
  await analyze(page, vi);
  await page.screenshot({ path: '../reports/screenshots/workspace-desktop.png' });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.screenshot({ path: '../reports/screenshots/workspace-mobile.png' });
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto('/evaluation');
  await expect(page.getByText(/Báo cáo khớp/)).toBeVisible();
  await page.screenshot({ path: '../reports/screenshots/evaluation-desktop.png', fullPage: true });
});
