import { describe, expect, it, vi } from 'vitest';
import { fetchDemoCatalog } from '../src/api/client';
import { demoCatalog } from './fixtures';

describe('REST boundary', () => {
  it.each([
    {}, { mode: 'real', projects: [] }, { mode: 'synthetic-demo', projects: [{}] },
    { ...demoCatalog, projects: [demoCatalog.projects[0], demoCatalog.projects[0]] },
  ])('rejects invalid or duplicate catalog data', async value => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(Response.json(value)));
    await expect(fetchDemoCatalog(new AbortController().signal)).rejects.toThrow();
  });

  it('rejects HTTP failure and sends an abortable same-origin request', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('synthetic private detail', { status: 500 })));
    const controller = new AbortController();
    await expect(fetchDemoCatalog(controller.signal)).rejects.toThrow('Demo catalog request failed');
    expect(fetch).toHaveBeenCalledWith('/api/v1/demo/catalog', expect.objectContaining({ signal: controller.signal }));
  });
});
