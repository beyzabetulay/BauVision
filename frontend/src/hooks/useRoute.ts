import { useEffect, useState } from 'react';
import { routeIds, type RouteId } from '../types/application';

function readRoute(): RouteId | null {
  const value = window.location.hash.replace(/^#\/?/, '') || 'dashboard';
  return routeIds.includes(value as RouteId) ? value as RouteId : null;
}

export function useRoute() {
  const [route, setRoute] = useState(readRoute);
  useEffect(() => {
    const changed = () => setRoute(readRoute());
    window.addEventListener('hashchange', changed);
    return () => window.removeEventListener('hashchange', changed);
  }, []);
  return route;
}
