import { useEffect, useState } from 'react';
import { fetchDemoCatalog } from '../api/client';
import type { DemoCatalog } from '../types/application';

export type CatalogState = { status: 'loading' } | { status: 'error' } | { status: 'ready'; catalog: DemoCatalog };

export function useDemoCatalog() {
  const [state, setState] = useState<CatalogState>({ status: 'loading' });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    let active = true;
    setState({ status: 'loading' });
    const timeout = window.setTimeout(() => controller.abort(), 10_000);
    fetchDemoCatalog(controller.signal).then(
      catalog => { if (active) setState({ status: 'ready', catalog }); },
      () => { if (active) setState({ status: 'error' }); },
    ).finally(() => window.clearTimeout(timeout));
    return () => { active = false; controller.abort(); window.clearTimeout(timeout); };
  }, [attempt]);
  return { state, retry: () => setAttempt(value => value + 1) };
}
