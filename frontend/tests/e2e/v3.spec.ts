import { expect, test } from '@playwright/test';

const text = 'Member Name: Tumur Tumen\nEmail: tumur.tumen@example.com\nFax: +33 2 41 35 82 24\nNotes: Tumur trained with Bobo today.';

test('v3: sensitivity, manual marking, removal, mask styles, shortcut and TXT import', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto('/workspace');
  const input = page.getByRole('textbox', { name: 'Văn bản gốc', exact: true });
  await input.fill(text);
  await input.press('Control+Enter');
  const output = page.getByRole('textbox', { name: 'Bản đã che', exact: true });
  await expect(output).toBeVisible();
  await expect(output).toHaveValue(/\[EMAIL_1\]/);

  // Recall mode re-analyzes and can only add spans compared with balanced.
  const balanced = await page.locator('mark').count();
  await page.getByRole('button', { name: 'Ưu tiên che đủ', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Ưu tiên che đủ', exact: true })).toHaveAttribute('aria-pressed', 'true');
  await expect(output).toBeVisible();
  await expect(output).toHaveValue(/\[PHONE_1\]/);  // recall always adds fax/international phone rules
  expect(await page.locator('mark').count()).toBeGreaterThanOrEqual(balanced);

  // Manually mark "Bobo" as a person.
  await page.evaluate(() => {
    const root = document.querySelector('[data-testid="highlighted-text"]')!;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      const at = node.textContent!.indexOf('Bobo');
      if (at >= 0 && !node.parentElement!.closest('[data-skip]')) {
        const range = document.createRange(); range.setStart(node, at); range.setEnd(node, at + 4);
        const selection = window.getSelection()!; selection.removeAllRanges(); selection.addRange(range);
        root.dispatchEvent(new MouseEvent('mouseup', { bubbles: true }));
        return;
      }
    }
  });
  await page.getByRole('button', { name: 'Tên người', exact: true }).click();
  await expect(page.locator('mark').filter({ hasText: 'Bobo' })).toBeVisible();
  await expect(output).not.toHaveValue(/Bobo/);
  await expect(page.getByText('Thủ công', { exact: false }).first()).toBeVisible();

  // Remove the manual span again.
  const group = page.locator('.entity-group').filter({ hasText: 'Bobo' });
  await group.getByRole('button', { name: /lần/ }).click();
  await group.getByRole('button', { name: /Xóa vị trí 1 của Bobo/ }).click();
  await expect(page.locator('mark').filter({ hasText: 'Bobo' })).toHaveCount(0);
  await expect(output).toHaveValue(/Bobo/);

  // Partial masking keeps a hint; surrogate uses reserved example values.
  await page.getByRole('combobox', { name: 'Kiểu che', exact: true }).selectOption('partial');
  await expect(output).toHaveValue(/t\*\*\*@example\.com/);
  await page.getByRole('combobox', { name: 'Kiểu che', exact: true }).selectOption('surrogate');
  await expect(output).toHaveValue(/user1@example\.com/);

  // TXT import replaces the document and clears the previous analysis.
  await page.getByRole('button', { name: 'Chỉnh sửa', exact: true }).click();
  await page.getByLabel('Chọn file TXT').setInputFiles({ name: 'note.txt', mimeType: 'text/plain', buffer: Buffer.from('\uFEFFCall Ann Lee at 555-123-4567.') });
  await expect(input).toHaveValue('Call Ann Lee at 555-123-4567.');
  await expect(output).not.toBeVisible();
  expect(errors).toEqual([]);
});

test('v3: non-English warning and evaluation v3 section', async ({ page }) => {
  await page.goto('/workspace');
  await page.getByRole('textbox', { name: 'Văn bản gốc', exact: true }).fill('Xin chào, tôi tên là Nguyễn Văn An, số điện thoại của tôi là 0912 345 678.');
  await expect(page.getByRole('note').filter({ hasText: 'không phải tiếng Anh' })).toBeVisible();
  await page.goto('/evaluation');
  await expect(page.getByRole('heading', { name: /Thí nghiệm v3/ })).toBeVisible();
});
