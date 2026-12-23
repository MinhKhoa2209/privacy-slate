import { expect, test, type Page } from '@playwright/test';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import AxeBuilder from '@axe-core/playwright';

const viText =
  'Họ và tên: Trần Thị Bích Ngọc\nSố CCCD: 079203001234\nĐiện thoại: 0912 345 678\n😀 Email: ngoc.tran@gmail.com\r\nGhi chú: mã đơn hàng 0981234567 không phải số điện thoại.';
const shots = '../reports/screenshots/mono-ink';

async function analyze(page: Page, text: string) {
  await page.goto('/workspace');
  await page.getByRole('textbox', { name: 'Văn bản cần kiểm tra' }).fill(text);
  await expect(
    page.getByRole('button', { name: 'Tìm thông tin nhạy cảm', exact: true }),
  ).toBeEnabled();
  await page.getByRole('button', { name: 'Tìm thông tin nhạy cảm', exact: true }).click();
  await expect(page.getByTestId('document-view')).toBeVisible();
}
async function exportView(page: Page) {
  await page.getByRole('button', { name: 'Xem trước và xuất', exact: true }).click();
  await expect(page.getByTestId('masked-view')).toBeVisible();
}
async function pick(page: Page, name: string) {
  const chooser = page.waitForEvent('filechooser');
  if (await page.getByRole('button', { name: 'Tùy chọn tài liệu', exact: true }).isVisible()) {
    await page.getByRole('button', { name: 'Tùy chọn tài liệu', exact: true }).click();
    await page.getByRole('menuitem', { name: 'Thay tài liệu', exact: true }).click();
  } else if (await page.getByRole('button', { name: 'Đổi tệp', exact: true }).isVisible())
    await page.getByRole('button', { name: 'Đổi tệp', exact: true }).click();
  else {
    await page.getByRole('tab', { name: 'Tải tài liệu', exact: true }).click();
    await page.getByRole('button', { name: 'Chọn tệp', exact: true }).click();
  }
  if (await page.getByRole('dialog', { name: 'Thay tài liệu đang làm?' }).isVisible())
    await page.getByRole('button', { name: 'Tiếp tục', exact: true }).click();
  await (await chooser).setFiles(`../backend/tests/fixtures/documents/${name}`);
}
async function noOverflow(page: Page) {
  const dimensions = await page.evaluate(() => ({
    width: innerWidth,
    viewport: document.documentElement.clientWidth,
    body: document.body.scrollWidth,
    root: document.documentElement.scrollWidth,
  }));
  expect(dimensions.body, JSON.stringify(dimensions)).toBeLessThanOrEqual(dimensions.viewport);
  expect(dimensions.root, JSON.stringify(dimensions)).toBeLessThanOrEqual(dimensions.viewport);
}

test('Vietnamese review, keyboard, undo, manual annotation, sensitivity and session reset', async ({
  page,
}) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await analyze(page, viText);
  const view = page.getByTestId('document-view');
  await expect(view.locator('mark')).toHaveCount(4);
  await expect(view.locator('mark[data-label=PHONE]')).toHaveCount(1);
  await view.focus();
  await page.keyboard.press('j');
  await page.keyboard.press('Space');
  await expect(
    page.getByRole('checkbox', { name: 'Che 079203001234', exact: true }),
  ).not.toBeChecked();
  await page.getByRole('tab', { name: 'Bản đã che', exact: true }).click();
  await expect(page.getByTestId('masked-view')).toContainText('079203001234');
  await page.getByRole('button', { name: 'Hoàn tác', exact: true }).click();
  await expect(page.getByTestId('masked-view')).not.toContainText('079203001234');
  await page.getByRole('tab', { name: 'Bản gốc', exact: true }).click();
  await view.evaluate((el) => {
    const node = [...el.childNodes].find(
      (n) => n.nodeType === 3 && n.textContent!.includes('Ghi chú'),
    )!;
    const start = node.textContent!.indexOf('Ghi chú');
    const range = document.createRange();
    range.setStart(node, start);
    range.setEnd(node, start + 7);
    const selection = window.getSelection()!;
    selection.removeAllRanges();
    selection.addRange(range);
  });
  await view.focus();
  await page.keyboard.press('m');
  await page.getByLabel('Loại thông tin cần đánh dấu').selectOption('PERSON');
  await page.getByRole('button', { name: 'Đánh dấu thông tin', exact: true }).click();
  await expect(view.locator('mark', { hasText: 'Ghi chú' })).toBeVisible();
  await page.getByRole('button', { name: 'Độ nhạy: Cân bằng', exact: true }).click();
  await page.getByRole('radio', { name: /Ưu tiên ít bỏ sót/ }).check();
  await page.getByRole('button', { name: 'Áp dụng', exact: true }).click();
  await expect(view.locator('mark', { hasText: 'Ghi chú' })).toBeVisible();
  await page.getByRole('button', { name: 'Tùy chọn tài liệu', exact: true }).click();
  await page.getByRole('menuitem', { name: 'Xóa phiên', exact: true }).click();
  await page.getByRole('button', { name: 'Tiếp tục', exact: true }).click();
  await expect(page.getByRole('textbox', { name: 'Văn bản cần kiểm tra' })).toHaveValue('');
  await expect(page.getByText('Đã xóa tài liệu và kết quả khỏi phiên này.')).toBeVisible();
  expect(errors).toEqual([]);
});

test('brand returns to a fresh intake from paste, upload, review, export and evaluation', async ({ page }) => {
  const home = page.getByRole('link', { name: 'Privacy Slate', exact: true });
  const input = page.getByRole('textbox', { name: 'Văn bản cần kiểm tra' });
  await page.goto('/workspace');
  await input.fill('Bản nháp');
  await home.click();
  await expect(input).toHaveValue('');
  await page.getByRole('tab', { name: 'Tải tài liệu', exact: true }).click();
  await home.click();
  await expect(input).toBeVisible();

  await analyze(page, viText);
  await page.getByRole('link', { name: 'Đánh giá', exact: true }).click();
  await page.getByRole('link', { name: 'Rà soát', exact: true }).click();
  await expect(page.getByTestId('document-view')).toBeVisible();
  await home.click();
  await expect(input).toHaveValue('');
  await expect(page.getByTestId('document-view')).toHaveCount(0);

  await analyze(page, viText);
  await exportView(page);
  await home.click();
  await expect(input).toHaveValue('');
  await expect(page.getByTestId('masked-view')).toHaveCount(0);

  await analyze(page, viText);
  await page.getByRole('checkbox', { name: 'Che 079203001234', exact: true }).uncheck();
  await home.click();
  const confirmation = page.getByRole('dialog', { name: 'Về màn hình nhập tài liệu?' });
  await confirmation.getByRole('button', { name: 'Quay lại', exact: true }).click();
  await expect(page.getByRole('checkbox', { name: 'Che 079203001234', exact: true })).not.toBeChecked();
  await page.getByRole('link', { name: 'Đánh giá', exact: true }).click();
  await home.click();
  await confirmation.getByRole('button', { name: 'Tiếp tục', exact: true }).click();
  await expect(page).toHaveURL(/\/workspace$/);
  await expect(input).toHaveValue('');
  await expect(page.getByRole('button', { name: 'Tìm thông tin nhạy cảm', exact: true })).toBeDisabled();
});

test('copy and TXT export exactly match preview, with retained regions and emoji', async ({
  page,
}) => {
  await analyze(page, viText);
  await page.getByRole('checkbox', { name: 'Che 079203001234', exact: true }).uncheck();
  await exportView(page);
  const text = await page.getByTestId('masked-view').textContent();
  expect(text).toContain('😀 Email: [EMAIL_1]\n');
  await page.getByRole('button', { name: 'Sao chép văn bản đã che', exact: true }).click();
  await expect(page.getByRole('status').filter({ hasText: 'Đã sao chép' })).toBeVisible();
  const clipboard = await page.evaluate(() => navigator.clipboard.readText());
  expect(clipboard.replace(/\r\n/g, '\n')).toBe(text!.replace(/\r\n/g, '\n'));
  const download = page.waitForEvent('download');
  await page.getByRole('button', { name: /Tải bản đã che/ }).click();
  const file = await download;
  expect(file.suggestedFilename()).toBe('van-ban-da-che.txt');
  expect((await readFile((await file.path())!)).toString('utf8')).toBe(text);
  await expect(page.getByText('Có 1 vùng được giữ nguyên trong bản xuất.')).toBeVisible();
});

test('English, mixed text and no results preserve truthful limits', async ({ page }) => {
  await analyze(page, 'Please contact Alice Smith at alice@example.com or call +1 202-555-0147.');
  await expect(page.getByTestId('document-view').locator('mark')).toHaveCount(3);
  await analyze(page, 'Hi anh Nguyễn Văn An, please email an@example.com.');
  await expect(page.getByTestId('document-view').locator('mark[data-label=EMAIL]')).toHaveCount(1);
  await analyze(page, 'The weather is nice today.');
  await expect(
    page.getByRole('status').filter({ hasText: 'Không thấy loại thông tin được hỗ trợ' }),
  ).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Chưa có vùng được tìm thấy' })).toBeVisible();
  await exportView(page);
  await expect(page.getByTestId('masked-view')).toContainText('The weather is nice today.');
});

test('DOCX and PDF extraction, native-format downloads, and failed replacement preserve the current file', async ({
  page,
}) => {
  await page.goto('/workspace');
  await pick(page, 'sample.pdf');
  await expect(page.getByRole('heading', { name: 'sample.pdf', exact: true })).toBeVisible();
  await expect(page.getByRole('region', { name: 'Văn bản trích xuất' })).toBeVisible();
  await page.getByRole('button', { name: 'Tìm thông tin nhạy cảm', exact: true }).click();
  await expect(page.getByTestId('document-view').getByText('Trang 1')).toBeVisible();
  await exportView(page);
  await expect(page.getByTestId('masked-view')).not.toContainText('Nguyễn Văn An');
  await expect(page.getByLabel('Định dạng tải xuống')).toHaveValue('pdf');
  await expect(page.getByText(/Chữ vốn nằm trong ảnh chưa được che/)).toBeVisible();
  const pdfDownload = page.waitForEvent('download');
  await page.getByRole('button', { name: /Tải bản đã che/ }).click();
  const pdfPath = (await (await pdfDownload).path())!;
  expect((await readFile(pdfPath)).subarray(0, 5).toString()).toBe('%PDF-');
  await mkdir('../reports/ui-validation', { recursive: true });
  await writeFile('../reports/ui-validation/sample-da-che.pdf', await readFile(pdfPath));
  await pick(page, 'sample.docx');
  await page.getByRole('button', { name: 'Tìm thông tin nhạy cảm', exact: true }).click();
  await expect(page.getByTestId('document-view').locator('mark[data-label=PERSON]')).toHaveCount(2);
  await exportView(page);
  await expect(page.getByLabel('Định dạng tải xuống')).toHaveValue('docx');
  const docxDownload = page.waitForEvent('download');
  await page.getByRole('button', { name: /Tải bản đã che/ }).click();
  const docx = await docxDownload;
  expect(docx.suggestedFilename()).toBe('sample-da-che.docx');
  const docxPath = (await docx.path())!;
  expect((await readFile(docxPath)).subarray(0, 2).toString()).toBe('PK');
  await writeFile('../reports/ui-validation/sample-da-che.docx', await readFile(docxPath));
  await pick(page, 'locked.pdf');
  await expect(page.getByRole('alert')).toContainText('Tệp có mật khẩu');
  await expect(page.getByRole('heading', { name: 'sample.docx', exact: true })).toBeVisible();
  await expect(page.getByTestId('masked-view')).toBeVisible();
});

test('masked tab never falls back to original text during delayed or failed render', async ({
  page,
}) => {
  await analyze(page, viText);
  await page.getByRole('tab', { name: 'Bản đã che', exact: true }).click();
  await expect(page.getByTestId('masked-view')).toBeVisible();
  let release!: () => void;
  const hold = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route('**/api/v1/render', async (route) => {
    await hold;
    await route.fulfill({ status: 500, json: { error: { code: 'REQUEST_FAILED' } } });
  });
  await page.getByRole('checkbox', { name: 'Che 079203001234', exact: true }).uncheck();
  await expect(page.getByText('Đang cập nhật bản đã che…')).toBeVisible();
  await expect(page.getByTestId('document-view')).toHaveCount(0);
  await expect(page.getByTestId('masked-view')).toHaveCount(0);
  await expect(page.getByRole('tab', { name: 'Bản đã che', exact: true })).toHaveAttribute(
    'aria-selected',
    'true',
  );
  release();
  await page.getByRole('button', { name: 'Thử tạo lại bản đã che', exact: true }).waitFor();
  await expect(page.getByTestId('document-view')).toHaveCount(0);
  await page.unroute('**/api/v1/render');
  await page.getByRole('button', { name: 'Thử tạo lại bản đã che', exact: true }).click();
  await expect(page.getByTestId('masked-view')).toContainText('079203001234');
});

test('entity search, type filtering, linked selection, removal and undo', async ({ page }) => {
  await analyze(page, viText);
  await page.getByRole('textbox', { name: 'Tìm giá trị phát hiện' }).fill('ngoc.tran');
  await expect(page.locator('.entity-item')).toHaveCount(1);
  await page.getByRole('textbox', { name: 'Tìm giá trị phát hiện' }).fill('');
  await page.getByLabel('Lọc loại thông tin').selectOption('PERSON');
  await expect(page.locator('.entity-item')).toHaveCount(1);
  await page.getByRole('button', { name: 'Chi tiết Trần Thị Bích Ngọc', exact: true }).click();
  await page.getByRole('button', { name: 'Nhận diện nhầm', exact: true }).click();
  await expect(page.getByTestId('document-view').locator('mark')).toHaveCount(3);
  await page.getByRole('button', { name: 'Hoàn tác', exact: true }).click();
  await expect(page.getByTestId('document-view').locator('mark')).toHaveCount(4);
  await page.getByLabel('Lọc loại thông tin').selectOption('');
  await page.getByRole('button', { name: /ngoc.tran@gmail.com Email/ }).click();
  await expect(page.locator('mark.active')).toContainText('ngoc.tran@gmail.com');
});

test('evaluation separates current, historical datasets, history and methodology', async ({
  page,
}) => {
  await page.goto('/evaluation');
  await expect(
    page.getByText('Báo cáo khớp với hệ thống đang chạy', { exact: true }),
  ).toBeVisible();
  await expect(page.getByLabel('Ngôn ngữ và tập đánh giá')).toHaveValue('vi_test_v3');
  await expect(page.getByRole('rowheader', { name: 'Địa chỉ', exact: true })).toBeVisible();
  await page.getByLabel('Ngôn ngữ và tập đánh giá').selectOption('mixed_test_v3');
  await expect(page.locator('.headline')).toContainText('85,60%');
  await page.getByRole('tab', { name: 'Lịch sử', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'So sánh v2 và v3', exact: true })).toBeVisible();
  await expect(page.getByLabel('Tập dữ liệu đã xem')).toHaveValue('vi_test_v2');
  await page.getByRole('tab', { name: 'Phương pháp', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Dữ liệu và phương pháp', exact: true })).toBeVisible();
  await expect(page.locator('body')).not.toContainText(/undefined|NaN|Chưa nhận diện địa chỉ/);
});

test('stale, missing and unavailable evaluation states offer recovery without showing current scores', async ({
  page,
}) => {
  const current = await (await page.request.get('/api/v1/evaluation')).json();
  for (const status of ['stale', 'missing']) {
    await page.route('**/api/v1/evaluation', (route) =>
      route.fulfill({
        json: { ...current, status, report: null, checks: { rules_version: false } },
      }),
    );
    await page.goto('/evaluation');
    await expect(page.getByRole('button', { name: 'Tải lại báo cáo', exact: true })).toBeVisible();
    await expect(page.locator('.headline')).toHaveCount(0);
    await page.unroute('**/api/v1/evaluation');
  }
  await page.route('**/api/v1/evaluation', (route) =>
    route.fulfill({ status: 503, json: { error: { code: 'OFFLINE' } } }),
  );
  await page.goto('/evaluation');
  await expect(page.getByRole('button', { name: 'Thử lại', exact: true })).toBeVisible();
  await page.unroute('**/api/v1/evaluation');
  await page.getByRole('button', { name: 'Thử lại', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Kết quả hiện hành' })).toBeVisible();
});

test('mobile review locates regions, exports, opens help and restores focus', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await analyze(page, viText);
  await expect(
    page.getByRole('button', { name: 'Xem trước và xuất', exact: true }),
  ).toBeInViewport();
  await page.getByRole('button', { name: /Danh sách vùng/ }).click();
  await expect(page.getByRole('textbox', { name: 'Tìm giá trị phát hiện' })).toBeVisible();
  await page.getByRole('button', { name: /ngoc.tran@gmail.com Email/ }).click();
  await expect(page.getByTestId('document-view')).toBeVisible();
  await expect(page.locator('mark.active')).toContainText('ngoc.tran@gmail.com');
  await noOverflow(page);
  await exportView(page);
  await page.getByRole('radio', { name: /Che một phần/ }).check();
  await expect(page.getByTestId('masked-view')).toBeVisible();
  await noOverflow(page);
  await page.getByRole('button', { name: 'Trợ giúp', exact: true }).click();
  await expect(page.getByRole('dialog', { name: 'Sử dụng Privacy Slate' })).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(page.getByRole('button', { name: 'Trợ giúp', exact: true })).toBeFocused();
});

test('responsive layouts at 320, 390, 768, 1024 and 1440 pixels, including a 200% equivalent width', async ({
  page,
}) => {
  for (const width of [320, 390, 768, 1024, 1440]) {
    await page.setViewportSize({ width, height: 960 });
    await page.goto('/workspace');
    await noOverflow(page);
    await analyze(page, viText);
    await noOverflow(page);
    if (width >= 1024) {
      const inspector = await page.locator('.inspector').boundingBox();
      const document = await page.locator('.document-panel').boundingBox();
      expect(inspector!.x + inspector!.width).toBeLessThanOrEqual(document!.x + 1);
      // A short document should not be stretched into an empty viewport-height sheet.
      expect((await page.getByTestId('document-view').boundingBox())!.height).toBeLessThan(280);
    } else {
      await page.getByRole('button', { name: /Danh sách vùng/ }).click();
      await expect(page.locator('.inspector')).toBeVisible();
      await noOverflow(page);
      await page.getByRole('button', { name: 'Tài liệu', exact: true }).click();
    }
    await exportView(page);
    await noOverflow(page);
    await page.goto('/evaluation');
    await expect(page.getByRole('heading', { name: 'Kết quả hiện hành' })).toBeVisible();
    await noOverflow(page);
    for (const tab of ['Lịch sử', 'Phương pháp']) {
      await page.getByRole('tab', { name: tab, exact: true }).click();
      await noOverflow(page);
    }
  }
  // A 1440px desktop at 200% zoom has a 720 CSS-pixel layout viewport.
  await page.setViewportSize({ width: 720, height: 450 });
  await page.goto('/workspace');
  await noOverflow(page);
});

test('axe on intake, review, export, dialogs and evaluation at desktop and mobile', async ({
  page,
}) => {
  const check = async (where: string) => {
    const result = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
      .analyze();
    expect(
      result.violations
        .filter((v) => v.impact === 'serious' || v.impact === 'critical')
        .map((v) => `${where}: ${v.id} ${v.nodes.map((n) => n.target).join(',')}`),
    ).toEqual([]);
  };
  await page.goto('/workspace');
  await expect(page.getByText('Xử lý trên máy này', { exact: true })).toBeVisible();
  await check('intake');
  await analyze(page, viText);
  await check('review');
  await page.getByRole('button', { name: 'Phím tắt', exact: true }).click();
  await check('shortcuts');
  await page.keyboard.press('Escape');
  await exportView(page);
  await check('export');
  await page.setViewportSize({ width: 390, height: 844 });
  await check('mobile export');
  await page.goto('/evaluation');
  await expect(page.getByRole('heading', { name: 'Kết quả hiện hành' })).toBeVisible();
  await check('mobile evaluation');
  await page.getByRole('tab', { name: 'Phương pháp', exact: true }).click();
  await check('method');
  await page.getByRole('button', { name: 'Trợ giúp', exact: true }).click();
  await check('help');
});

test('repeated values support per-occurrence decisions and group indeterminate state', async ({
  page,
}) => {
  await analyze(page, 'Email: alice@example.com\nEmail xác nhận: alice@example.com');
  await expect(page.getByTestId('document-view').locator('mark[data-label=EMAIL]')).toHaveCount(2);
  await page.getByRole('button', { name: 'Chi tiết alice@example.com', exact: true }).click();
  await page
    .getByRole('checkbox', { name: 'Che lần 2 của alice@example.com', exact: true })
    .uncheck();
  await expect(
    page.getByRole('checkbox', { name: 'Che alice@example.com', exact: true }),
  ).toHaveJSProperty('indeterminate', true);
  await page.getByRole('tab', { name: 'Bản đã che', exact: true }).click();
  await expect(page.getByTestId('masked-view')).toHaveText(
    'Email: [EMAIL_1]\nEmail xác nhận: alice@example.com',
  );
});

test('cancelled extraction, invalid files and oversized uploads preserve an active session', async ({
  page,
}) => {
  await analyze(page, viText);
  let release!: () => void;
  const hold = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route('**/api/v1/extract', async (route) => {
    await hold;
    await route.fulfill({ status: 500, json: { error: { code: 'CORRUPTED' } } }).catch(() => {});
  });
  await pick(page, 'sample.docx');
  await expect(page.getByRole('status').filter({ hasText: 'Đang đọc sample.docx' })).toBeVisible();
  await page.getByRole('button', { name: 'Hủy', exact: true }).click();
  release();
  await page.unroute('**/api/v1/extract');
  await expect(page.getByTestId('document-view')).toContainText('Trần Thị Bích Ngọc');
  await expect(page.getByRole('checkbox', { name: 'Che 079203001234', exact: true })).toBeChecked();
  const choose = async (file: { name: string; mimeType: string; buffer: Buffer }) => {
    const chooser = page.waitForEvent('filechooser');
    await page.getByRole('button', { name: 'Tùy chọn tài liệu', exact: true }).click();
    await page.getByRole('menuitem', { name: 'Thay tài liệu', exact: true }).click();
    await (await chooser).setFiles(file);
  };
  await choose({
    name: 'broken.pdf',
    mimeType: 'application/pdf',
    buffer: Buffer.from('%PDF-1.4 invalid data'),
  });
  await expect(page.getByRole('alert')).toContainText('Không đọc được tệp');
  await expect(page.getByTestId('document-view')).toBeVisible();
  await choose({
    name: 'oversized.pdf',
    mimeType: 'application/pdf',
    buffer: Buffer.alloc(11 * 1024 * 1024),
  });
  await expect(page.getByRole('alert')).toContainText('10 MB');
  await expect(page.getByTestId('document-view')).toBeVisible();
});

test('editing from the document menu invalidates old results and preserves the input for correction', async ({
  page,
}) => {
  await analyze(page, viText);
  await page.getByRole('button', { name: 'Tùy chọn tài liệu', exact: true }).click();
  await page.getByRole('menuitem', { name: 'Sửa văn bản', exact: true }).click();
  await page.getByRole('button', { name: 'Tiếp tục', exact: true }).click();
  await expect(page.getByRole('textbox', { name: 'Văn bản cần kiểm tra' })).toHaveValue(
    viText.replace(/\r\n/g, '\n'),
  );
  await expect(page.getByTestId('document-view')).toHaveCount(0);
  await page.getByRole('textbox', { name: 'Văn bản cần kiểm tra' }).fill('Contact bob@example.com');
  await page.getByRole('button', { name: 'Tìm thông tin nhạy cảm', exact: true }).click();
  await exportView(page);
  await expect(page.getByTestId('masked-view')).toHaveText('Contact [EMAIL_1]');
});

test('local fonts, assets and content processing make no requests to external services', async ({
  page,
}) => {
  const external: string[] = [];
  page.on('request', (request) => {
    const url = new URL(request.url());
    if (url.protocol.startsWith('http') && !['127.0.0.1', 'localhost'].includes(url.hostname))
      external.push(url.origin);
  });
  await analyze(page, viText);
  await exportView(page);
  await page.goto('/evaluation');
  await expect(page.getByRole('heading', { name: 'Kết quả hiện hành' })).toBeVisible();
  expect(external).toEqual([]);
});

test('a 200000-character document with 1000 simulated regions stays searchable and fits a narrow viewport', async ({
  page,
}) => {
  // This verifies rendering and filtering at scale; it does not benchmark the detection engine.
  const text = Array.from({ length: 1000 }, (_, i) => `Contact ${String(i).padStart(4, '0')}\n`)
    .join('')
    .padEnd(200_000, 'x');
  const hash = 'a'.repeat(64);
  const spans = Array.from({ length: 1000 }, (_, i) => ({
    id: `entity-${i}`,
    start: i * 13,
    end: i * 13 + 12,
    label: 'PERSON',
    group_id: `group-${i}`,
    placeholder: `[PERSON_${i + 1}]`,
    detectors: ['manual'],
    confidence: null,
  }));
  await page.route('**/api/v1/analyze', (route) =>
    route.fulfill({
      json: {
        document_hash: hash,
        engine_version: 'ui-fixture',
        mode: 'hybrid',
        language: 'en',
        offset_unit: 'unicode_code_point',
        warnings: [],
        spans,
      },
    }),
  );
  await page.route('**/api/v1/render', (route) =>
    route.fulfill({
      json: {
        document_hash: hash,
        masked_text: '[1000 simulated replacements]',
        replaced_occurrences: 1000,
        retained_occurrences: 0,
        unique_replacements: 1000,
        warnings: [],
      },
    }),
  );
  await analyze(page, text);
  await expect(page.locator('.entity-item')).toHaveCount(1000);
  await page.getByRole('textbox', { name: 'Tìm giá trị phát hiện' }).fill('Contact 0999');
  await expect(page.locator('.entity-item')).toHaveCount(1);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole('button', { name: /Danh sách vùng/ }).click();
  await noOverflow(page);
});

test('screenshots of all Mono Ink screens for direct visual review', async ({ page }) => {
  await mkdir(shots, { recursive: true });
  await page.setViewportSize({ width: 1440, height: 960 });
  await page.goto('/workspace');
  await expect(page.getByText('Xử lý trên máy này', { exact: true })).toBeVisible();
  await page.screenshot({ path: `${shots}/intake-desktop.png`, fullPage: true });
  await page.getByRole('tab', { name: 'Tải tài liệu', exact: true }).click();
  await page.screenshot({ path: `${shots}/upload-desktop.png`, fullPage: true });
  await analyze(page, viText);
  await page.screenshot({ path: `${shots}/review-desktop.png`, fullPage: true });
  await exportView(page);
  await page.screenshot({ path: `${shots}/export-desktop.png`, fullPage: true });
  await page.goto('/evaluation');
  await expect(page.getByRole('heading', { name: 'Kết quả hiện hành' })).toBeVisible();
  await page.screenshot({ path: `${shots}/evaluation-desktop.png`, fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.screenshot({ path: `${shots}/evaluation-mobile.png`, fullPage: true });
  await page.goto('/workspace');
  await page.screenshot({ path: `${shots}/intake-mobile.png`, fullPage: true });
  await analyze(page, viText);
  await page.screenshot({ path: `${shots}/review-mobile.png`, fullPage: true });
  await page.getByRole('button', { name: /Danh sách vùng/ }).click();
  await page.screenshot({ path: `${shots}/entities-mobile.png`, fullPage: true });
  await exportView(page);
  await page.screenshot({ path: `${shots}/export-mobile.png`, fullPage: true });
});
