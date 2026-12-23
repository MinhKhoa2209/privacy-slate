import { expect, test, type Page } from '@playwright/test';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import AxeBuilder from '@axe-core/playwright';

const sampleText =
  'Full name: Emily Carter\nPhone number: 707-859-9753\n😀 Email: emily.carter@example.com\r\nNote: order CUS-834125 was delivered on Monday.';
const shots = '../reports/screenshots/mono-ink';

async function analyze(page: Page, text: string) {
  await page.goto('/workspace');
  await page.getByRole('textbox', { name: 'Text to check' }).fill(text);
  await expect(
    page.getByRole('button', { name: 'Search text', exact: true }),
  ).toBeEnabled();
  await page.getByRole('button', { name: 'Search text', exact: true }).click();
  await expect(page.getByTestId('document-view')).toBeVisible();
}
async function exportView(page: Page) {
  await page.getByRole('button', { name: 'Preview and export', exact: true }).click();
  await expect(page.getByTestId('masked-view')).toBeVisible();
}
async function pick(page: Page, name: string) {
  const chooser = page.waitForEvent('filechooser');
  if (await page.getByRole('button', { name: 'Document options', exact: true }).isVisible()) {
    await page.getByRole('button', { name: 'Document options', exact: true }).click();
    await page.getByRole('menuitem', { name: 'Replace document', exact: true }).click();
  } else if (await page.getByRole('button', { name: 'Change file', exact: true }).isVisible())
    await page.getByRole('button', { name: 'Change file', exact: true }).click();
  else {
    await page.getByRole('tab', { name: 'Upload file', exact: true }).click();
    await page.getByRole('button', { name: 'Choose file', exact: true }).click();
  }
  if (await page.getByRole('dialog', { name: 'Replace the current document?' }).isVisible())
    await page.getByRole('button', { name: 'Continue', exact: true }).click();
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

test('review, keyboard, undo, manual annotation, sensitivity and session reset', async ({
  page,
}) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await analyze(page, sampleText);
  const view = page.getByTestId('document-view');
  await expect(view.locator('mark')).toHaveCount(3);
  await expect(view.locator('mark[data-label=PHONE]')).toHaveCount(1);
  await view.focus();
  await page.keyboard.press('j');
  await page.keyboard.press('Space');
  await expect(
    page.getByRole('checkbox', { name: 'Mask 707-859-9753', exact: true }),
  ).not.toBeChecked();
  await page.getByRole('tab', { name: 'Masked', exact: true }).click();
  await expect(page.getByTestId('masked-view')).toContainText('707-859-9753');
  await page.getByRole('button', { name: 'Undo', exact: true }).click();
  await expect(page.getByTestId('masked-view')).not.toContainText('707-859-9753');
  await page.getByRole('tab', { name: 'Original', exact: true }).click();
  await view.evaluate((el) => {
    const node = [...el.childNodes].find(
      (n) => n.nodeType === 3 && n.textContent!.includes('Note'),
    )!;
    const start = node.textContent!.indexOf('Note');
    const range = document.createRange();
    range.setStart(node, start);
    range.setEnd(node, start + 4);
    const selection = window.getSelection()!;
    selection.removeAllRanges();
    selection.addRange(range);
  });
  await view.focus();
  await page.keyboard.press('m');
  await page.getByLabel('Type of information').selectOption('PERSON');
  await page.getByRole('button', { name: 'Mark as sensitive', exact: true }).click();
  await expect(view.locator('mark', { hasText: 'Note' })).toBeVisible();
  await page.getByRole('button', { name: 'Mode: Balanced', exact: true }).click();
  await page.getByRole('radio', { name: /Catch more/ }).check();
  await page.getByRole('button', { name: 'Apply', exact: true }).click();
  await expect(view.locator('mark', { hasText: 'Note' })).toBeVisible();
  await page.getByRole('button', { name: 'Document options', exact: true }).click();
  await page.getByRole('menuitem', { name: 'Clear session', exact: true }).click();
  await page.getByRole('button', { name: 'Continue', exact: true }).click();
  await expect(page.getByRole('textbox', { name: 'Text to check' })).toHaveValue('');
  await expect(page.getByText('The document and results were cleared from this session.')).toBeVisible();
  expect(errors).toEqual([]);
});

test('brand returns to a fresh intake from paste, upload, review, export and evaluation', async ({ page }) => {
  const home = page.getByRole('link', { name: 'Privacy Slate', exact: true });
  const input = page.getByRole('textbox', { name: 'Text to check' });
  await page.goto('/workspace');
  await input.fill('Draft');
  await home.click();
  await expect(input).toHaveValue('');
  await page.getByRole('tab', { name: 'Upload file', exact: true }).click();
  await home.click();
  await expect(input).toBeVisible();

  await analyze(page, sampleText);
  await page.getByRole('link', { name: 'Evaluation', exact: true }).click();
  await page.getByRole('link', { name: 'Review', exact: true }).click();
  await expect(page.getByTestId('document-view')).toBeVisible();
  await home.click();
  await expect(input).toHaveValue('');
  await expect(page.getByTestId('document-view')).toHaveCount(0);

  await analyze(page, sampleText);
  await exportView(page);
  await home.click();
  await expect(input).toHaveValue('');
  await expect(page.getByTestId('masked-view')).toHaveCount(0);

  await analyze(page, sampleText);
  await page.getByRole('checkbox', { name: 'Mask 707-859-9753', exact: true }).uncheck();
  await home.click();
  const confirmation = page.getByRole('dialog', { name: 'Return to the start screen?' });
  await confirmation.getByRole('button', { name: 'Go back', exact: true }).click();
  await expect(page.getByRole('checkbox', { name: 'Mask 707-859-9753', exact: true })).not.toBeChecked();
  await page.getByRole('link', { name: 'Evaluation', exact: true }).click();
  await home.click();
  await confirmation.getByRole('button', { name: 'Continue', exact: true }).click();
  await expect(page).toHaveURL(/\/workspace$/);
  await expect(input).toHaveValue('');
  await expect(page.getByRole('button', { name: 'Search text', exact: true })).toBeDisabled();
});

test('copy and TXT export exactly match preview, with retained regions and emoji', async ({
  page,
}) => {
  await analyze(page, sampleText);
  await page.getByRole('checkbox', { name: 'Mask 707-859-9753', exact: true }).uncheck();
  await exportView(page);
  const text = await page.getByTestId('masked-view').textContent();
  expect(text).toContain('😀 Email: [EMAIL_1]\n');
  await page.getByRole('button', { name: 'Copy masked text', exact: true }).click();
  await expect(page.getByRole('status').filter({ hasText: 'Masked text copied' })).toBeVisible();
  const clipboard = await page.evaluate(() => navigator.clipboard.readText());
  expect(clipboard.replace(/\r\n/g, '\n')).toBe(text!.replace(/\r\n/g, '\n'));
  const download = page.waitForEvent('download');
  await page.getByRole('button', { name: /Download masked copy/ }).click();
  const file = await download;
  expect(file.suggestedFilename()).toBe('text-masked.txt');
  expect((await readFile((await file.path())!)).toString('utf8')).toBe(text);
  await expect(page.getByText('1 detected item stays visible in the export.')).toBeVisible();
});

test('English, other languages and no results preserve truthful limits', async ({ page }) => {
  await analyze(page, 'Please contact Alice Smith at alice@example.com or call +1 202-555-0147.');
  await expect(page.getByTestId('document-view').locator('mark')).toHaveCount(3);
  await expect(page.getByText('Part of this text is not in English.')).toHaveCount(0);
  await analyze(page, 'Bonjour Madame, nous vous remercions pour votre demande du 3 mai.');
  await expect(page.getByText('Part of this text is not in English.')).toBeVisible();
  await analyze(page, 'The weather is nice today.');
  await expect(
    page.getByRole('status').filter({ hasText: 'No supported type of information was found' }),
  ).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Nothing found' })).toBeVisible();
  await exportView(page);
  await expect(page.getByTestId('masked-view')).toContainText('The weather is nice today.');
});

test('DOCX and PDF extraction, native-format downloads, and failed replacement preserve the current file', async ({
  page,
}) => {
  await page.goto('/workspace');
  await pick(page, 'sample.pdf');
  await expect(page.getByRole('heading', { name: 'sample.pdf', exact: true })).toBeVisible();
  await expect(page.getByRole('region', { name: 'Extracted text' })).toBeVisible();
  await page.getByRole('button', { name: 'Search text', exact: true }).click();
  await expect(page.getByTestId('document-view').getByText('Page 1')).toBeVisible();
  await exportView(page);
  await expect(page.getByTestId('masked-view')).not.toContainText('Anna Whitfield');
  await expect(page.getByLabel('Download format')).toHaveValue('pdf');
  await expect(page.getByText(/Text inside existing pictures is not masked/)).toBeVisible();
  const pdfDownload = page.waitForEvent('download');
  await page.getByRole('button', { name: /Download masked copy/ }).click();
  const pdfPath = (await (await pdfDownload).path())!;
  expect((await readFile(pdfPath)).subarray(0, 5).toString()).toBe('%PDF-');
  await mkdir('../reports/ui-validation', { recursive: true });
  await writeFile('../reports/ui-validation/sample-masked.pdf', await readFile(pdfPath));
  await pick(page, 'sample.docx');
  await page.getByRole('button', { name: 'Search text', exact: true }).click();
  await expect(page.getByTestId('document-view').locator('mark[data-label=PERSON]')).toHaveCount(2);
  await exportView(page);
  await expect(page.getByLabel('Download format')).toHaveValue('docx');
  const docxDownload = page.waitForEvent('download');
  await page.getByRole('button', { name: /Download masked copy/ }).click();
  const docx = await docxDownload;
  expect(docx.suggestedFilename()).toBe('sample-masked.docx');
  const docxPath = (await docx.path())!;
  expect((await readFile(docxPath)).subarray(0, 2).toString()).toBe('PK');
  await writeFile('../reports/ui-validation/sample-masked.docx', await readFile(docxPath));
  await pick(page, 'locked.pdf');
  await expect(page.getByRole('alert')).toContainText('password-protected');
  await expect(page.getByRole('heading', { name: 'sample.docx', exact: true })).toBeVisible();
  await expect(page.getByTestId('masked-view')).toBeVisible();
});

test('masked tab never falls back to original text during delayed or failed render', async ({
  page,
}) => {
  await analyze(page, sampleText);
  await page.getByRole('tab', { name: 'Masked', exact: true }).click();
  await expect(page.getByTestId('masked-view')).toBeVisible();
  let release!: () => void;
  const hold = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route('**/api/v1/render', async (route) => {
    await hold;
    await route.fulfill({ status: 500, json: { error: { code: 'REQUEST_FAILED' } } });
  });
  await page.getByRole('checkbox', { name: 'Mask 707-859-9753', exact: true }).uncheck();
  await expect(page.getByText('Updating the masked copy…')).toBeVisible();
  await expect(page.getByTestId('document-view')).toHaveCount(0);
  await expect(page.getByTestId('masked-view')).toHaveCount(0);
  await expect(page.getByRole('tab', { name: 'Masked', exact: true })).toHaveAttribute(
    'aria-selected',
    'true',
  );
  release();
  await page.getByRole('button', { name: 'Try again', exact: true }).waitFor();
  await expect(page.getByTestId('document-view')).toHaveCount(0);
  await page.unroute('**/api/v1/render');
  await page.getByRole('button', { name: 'Try again', exact: true }).click();
  await expect(page.getByTestId('masked-view')).toContainText('707-859-9753');
});

test('entity search, type filtering, linked selection, removal and undo', async ({ page }) => {
  await analyze(page, sampleText);
  await page.getByRole('textbox', { name: 'Search detected values' }).fill('emily.carter');
  await expect(page.locator('.entity-item')).toHaveCount(1);
  await page.getByRole('textbox', { name: 'Search detected values' }).fill('');
  await page.getByLabel('Filter by type').selectOption('PERSON');
  await expect(page.locator('.entity-item')).toHaveCount(1);
  await page.getByRole('button', { name: 'Details for Emily Carter', exact: true }).click();
  await page.getByRole('button', { name: 'Not sensitive', exact: true }).click();
  await expect(page.getByTestId('document-view').locator('mark')).toHaveCount(2);
  await page.getByRole('button', { name: 'Undo', exact: true }).click();
  await expect(page.getByTestId('document-view').locator('mark')).toHaveCount(3);
  await page.getByLabel('Filter by type').selectOption('');
  await page.getByRole('button', { name: /emily.carter@example.com Email/ }).click();
  await expect(page.locator('mark.active')).toContainText('emily.carter@example.com');
});

test('evaluation separates current, historical datasets, history and methodology', async ({
  page,
}) => {
  await page.goto('/evaluation');
  await expect(
    page.getByText('This report matches the running system', { exact: true }),
  ).toBeVisible();
  await expect(page.getByRole('rowheader', { name: 'Name', exact: true })).toBeVisible();
  await expect(page.locator('.headline')).toContainText(/F1\d\d\.\d\d%/);
  await page.getByLabel('Detection mode').selectOption('recall');
  await expect(page.getByRole('table')).toContainText('Phone number');
  await page.getByRole('tab', { name: 'History', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'v2 and v3 compared', exact: true })).toBeVisible();
  await page.getByRole('tab', { name: 'Method', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Data and method', exact: true })).toBeVisible();
  await expect(page.locator('body')).not.toContainText(/undefined|NaN/);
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
    await expect(page.getByRole('button', { name: 'Reload report', exact: true })).toBeVisible();
    await expect(page.locator('.headline')).toHaveCount(0);
    await page.unroute('**/api/v1/evaluation');
  }
  await page.route('**/api/v1/evaluation', (route) =>
    route.fulfill({ status: 503, json: { error: { code: 'OFFLINE' } } }),
  );
  await page.goto('/evaluation');
  await expect(page.getByRole('button', { name: 'Retry', exact: true })).toBeVisible();
  await page.unroute('**/api/v1/evaluation');
  await page.getByRole('button', { name: 'Retry', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Current results' })).toBeVisible();
});

test('mobile review locates regions, exports, opens help and restores focus', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await analyze(page, sampleText);
  await expect(
    page.getByRole('button', { name: 'Preview and export', exact: true }),
  ).toBeInViewport();
  await page.getByRole('button', { name: /^Items/ }).click();
  await expect(page.getByRole('textbox', { name: 'Search detected values' })).toBeVisible();
  await page.getByRole('button', { name: /emily.carter@example.com Email/ }).click();
  await expect(page.getByTestId('document-view')).toBeVisible();
  await expect(page.locator('mark.active')).toContainText('emily.carter@example.com');
  await noOverflow(page);
  await exportView(page);
  await page.getByRole('radio', { name: /Partial mask/ }).check();
  await expect(page.getByTestId('masked-view')).toBeVisible();
  await noOverflow(page);
  await page.getByRole('button', { name: 'Help', exact: true }).click();
  await expect(page.getByRole('dialog', { name: 'Using Privacy Slate' })).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(page.getByRole('button', { name: 'Help', exact: true })).toBeFocused();
});

test('responsive layouts at 320, 390, 768, 1024 and 1440 pixels, including a 200% equivalent width', async ({
  page,
}) => {
  for (const width of [320, 390, 768, 1024, 1440]) {
    await page.setViewportSize({ width, height: 960 });
    await page.goto('/workspace');
    await noOverflow(page);
    await analyze(page, sampleText);
    await noOverflow(page);
    if (width >= 1024) {
      const inspector = await page.locator('.inspector').boundingBox();
      const document = await page.locator('.document-panel').boundingBox();
      expect(inspector!.x + inspector!.width).toBeLessThanOrEqual(document!.x + 1);
      // A short document should not be stretched into an empty viewport-height sheet.
      expect((await page.getByTestId('document-view').boundingBox())!.height).toBeLessThan(280);
    } else {
      await page.getByRole('button', { name: /^Items/ }).click();
      await expect(page.locator('.inspector')).toBeVisible();
      await noOverflow(page);
      await page.getByRole('button', { name: 'Document', exact: true }).click();
    }
    await exportView(page);
    await noOverflow(page);
    await page.goto('/evaluation');
    await expect(page.getByRole('heading', { name: 'Current results' })).toBeVisible();
    await noOverflow(page);
    for (const tab of ['History', 'Method']) {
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
  await expect(page.getByText('Runs on this computer', { exact: true })).toBeVisible();
  await check('intake');
  await analyze(page, sampleText);
  await check('review');
  await page.getByRole('button', { name: 'Shortcuts', exact: true }).click();
  await check('shortcuts');
  await page.keyboard.press('Escape');
  await exportView(page);
  await check('export');
  await page.setViewportSize({ width: 390, height: 844 });
  await check('mobile export');
  await page.goto('/evaluation');
  await expect(page.getByRole('heading', { name: 'Current results' })).toBeVisible();
  await check('mobile evaluation');
  await page.getByRole('tab', { name: 'Method', exact: true }).click();
  await check('method');
  await page.getByRole('button', { name: 'Help', exact: true }).click();
  await check('help');
});

test('repeated values support per-occurrence decisions and group indeterminate state', async ({
  page,
}) => {
  await analyze(page, 'Email: alice@example.com\nConfirm email: alice@example.com');
  await expect(page.getByTestId('document-view').locator('mark[data-label=EMAIL]')).toHaveCount(2);
  await page.getByRole('button', { name: 'Details for alice@example.com', exact: true }).click();
  await page
    .getByRole('checkbox', { name: 'Mask occurrence 2 of alice@example.com', exact: true })
    .uncheck();
  await expect(
    page.getByRole('checkbox', { name: 'Mask alice@example.com', exact: true }),
  ).toHaveJSProperty('indeterminate', true);
  await page.getByRole('tab', { name: 'Masked', exact: true }).click();
  await expect(page.getByTestId('masked-view')).toHaveText(
    'Email: [EMAIL_1]\nConfirm email: alice@example.com',
  );
});

test('cancelled extraction, invalid files and oversized uploads preserve an active session', async ({
  page,
}) => {
  await analyze(page, sampleText);
  let release!: () => void;
  const hold = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route('**/api/v1/extract', async (route) => {
    await hold;
    await route.fulfill({ status: 500, json: { error: { code: 'CORRUPTED' } } }).catch(() => {});
  });
  await pick(page, 'sample.docx');
  await expect(page.getByRole('status').filter({ hasText: 'Reading sample.docx' })).toBeVisible();
  await page.getByRole('button', { name: 'Cancel', exact: true }).click();
  release();
  await page.unroute('**/api/v1/extract');
  await expect(page.getByTestId('document-view')).toContainText('Emily Carter');
  await expect(page.getByRole('checkbox', { name: 'Mask 707-859-9753', exact: true })).toBeChecked();
  const choose = async (file: { name: string; mimeType: string; buffer: Buffer }) => {
    const chooser = page.waitForEvent('filechooser');
    await page.getByRole('button', { name: 'Document options', exact: true }).click();
    await page.getByRole('menuitem', { name: 'Replace document', exact: true }).click();
    await (await chooser).setFiles(file);
  };
  await choose({
    name: 'broken.pdf',
    mimeType: 'application/pdf',
    buffer: Buffer.from('%PDF-1.4 invalid data'),
  });
  await expect(page.getByRole('alert')).toContainText('could not be read');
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
  await analyze(page, sampleText);
  await page.getByRole('button', { name: 'Document options', exact: true }).click();
  await page.getByRole('menuitem', { name: 'Edit text', exact: true }).click();
  await page.getByRole('button', { name: 'Continue', exact: true }).click();
  await expect(page.getByRole('textbox', { name: 'Text to check' })).toHaveValue(
    sampleText.replace(/\r\n/g, '\n'),
  );
  await expect(page.getByTestId('document-view')).toHaveCount(0);
  await page.getByRole('textbox', { name: 'Text to check' }).fill('Contact bob@example.com');
  await page.getByRole('button', { name: 'Search text', exact: true }).click();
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
  await analyze(page, sampleText);
  await exportView(page);
  await page.goto('/evaluation');
  await expect(page.getByRole('heading', { name: 'Current results' })).toBeVisible();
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
  await page.getByRole('textbox', { name: 'Search detected values' }).fill('Contact 0999');
  await expect(page.locator('.entity-item')).toHaveCount(1);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole('button', { name: /^Items/ }).click();
  await noOverflow(page);
});

test('screenshots of all Mono Ink screens for direct visual review', async ({ page }) => {
  await mkdir(shots, { recursive: true });
  await page.setViewportSize({ width: 1440, height: 960 });
  await page.goto('/workspace');
  await expect(page.getByText('Runs on this computer', { exact: true })).toBeVisible();
  await page.screenshot({ path: `${shots}/intake-desktop.png`, fullPage: true });
  await page.getByRole('tab', { name: 'Upload file', exact: true }).click();
  await page.screenshot({ path: `${shots}/upload-desktop.png`, fullPage: true });
  await analyze(page, sampleText);
  await page.screenshot({ path: `${shots}/review-desktop.png`, fullPage: true });
  await exportView(page);
  await page.screenshot({ path: `${shots}/export-desktop.png`, fullPage: true });
  await page.goto('/evaluation');
  await expect(page.getByRole('heading', { name: 'Current results' })).toBeVisible();
  await page.screenshot({ path: `${shots}/evaluation-desktop.png`, fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.screenshot({ path: `${shots}/evaluation-mobile.png`, fullPage: true });
  await page.goto('/workspace');
  await page.screenshot({ path: `${shots}/intake-mobile.png`, fullPage: true });
  await analyze(page, sampleText);
  await page.screenshot({ path: `${shots}/review-mobile.png`, fullPage: true });
  await page.getByRole('button', { name: /^Items/ }).click();
  await page.screenshot({ path: `${shots}/entities-mobile.png`, fullPage: true });
  await exportView(page);
  await page.screenshot({ path: `${shots}/export-mobile.png`, fullPage: true });
});
