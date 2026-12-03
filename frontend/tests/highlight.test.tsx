import { render, screen } from '@testing-library/react';
import { expect, it } from 'vitest';
import { HighlightedText } from '../src/components/HighlightedText';
import type { Entity } from '../src/lib/types';
it('highlights the correct name after an emoji and renders HTML as text', () => {
  const text = '😀 Alice <script>bad()</script>\r\n';
  const entity: Entity = { id: 'id', start: 2, end: 7, label: 'PERSON', group_id: 'g', placeholder: '[PERSON_1]', detectors: [], confidence: null };
  const { container } = render(<HighlightedText text={text} spans={[entity]} selected={new Set(['id'])} />);
  expect(container.querySelector('mark')?.firstChild?.textContent).toBe('Alice');
  expect(container.querySelector('script')).toBeNull();
  expect(screen.getByTestId('highlighted-text').textContent).toContain('<script>bad()</script>\r\n');
});
