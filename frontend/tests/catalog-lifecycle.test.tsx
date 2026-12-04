import { act, renderHook, waitFor } from '@testing-library/react';
import { expect, it, vi } from 'vitest';
import { useDemoCatalog } from '../src/hooks/useDemoCatalog';

it('aborts pending catalog work on unmount', () => {
  vi.stubGlobal('fetch', vi.fn().mockImplementation(() => new Promise(() => {})));
  const { result, unmount } = renderHook(useDemoCatalog);
  expect(result.current.state.status).toBe('loading');
  const signal = vi.mocked(fetch).mock.calls[0][1]?.signal;
  unmount();
  expect(signal?.aborted).toBe(true);
});

it('times out a pending request and reports failure instead of indefinite loading', async () => {
  const timers = vi.spyOn(window, 'setTimeout');
  vi.stubGlobal('fetch', vi.fn().mockImplementation((_input, init: RequestInit) => new Promise((_resolve, reject) => {
    init.signal?.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')));
  })));
  const { result } = renderHook(useDemoCatalog);
  const callback = timers.mock.calls.find(([, delay]) => delay === 10_000)?.[0];
  expect(typeof callback).toBe('function');
  act(() => { if (typeof callback === 'function') callback(); });
  await waitFor(() => expect(result.current.state.status).toBe('error'));
});
