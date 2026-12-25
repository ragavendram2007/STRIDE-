import { useCallback, useEffect, useRef, useState } from 'react';
import { extractApiError, strideApi } from '../services/api';

/**
 * Reusable hook for fetching backend data with loading, error, manual refresh,
 * and optional honest polling interval.
 */
export function useApiQuery(fetcher, deps = [], { pollIntervalMs = null } = {}) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [lastUpdated, setLastUpdated] = useState(null);
  const mountedRef = useRef(true);

  const execute = useCallback(async () => {
    setLoading((prev) => (data === null ? true : prev));
    try {
      const result = await fetcher();
      if (!mountedRef.current) return;
      setData(result);
      setError(null);
      setLastUpdated(new Date());
    } catch (err) {
      if (!mountedRef.current) return;
      setError(extractApiError(err));
    } finally {
      if (mountedRef.current) {
        setLoading(false);
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  useEffect(() => {
    mountedRef.current = true;
    execute();
    return () => {
      mountedRef.current = false;
    };
  }, [execute]);

  useEffect(() => {
    if (!pollIntervalMs) return undefined;
    const id = setInterval(execute, pollIntervalMs);
    return () => clearInterval(id);
  }, [execute, pollIntervalMs]);

  return { data, loading, error, lastUpdated, refetch: execute };
}

/**
 * Hook that checks backend health periodically (every 30s).
 */
export function useBackendHealth(pollIntervalMs = 30000) {
  const [connected, setConnected] = useState(false);
  const [checking, setChecking] = useState(true);
  const [version, setVersion] = useState('—');

  const check = useCallback(async () => {
    try {
      const [health, root] = await Promise.all([
        strideApi.getHealth(),
        strideApi.getRoot().catch(() => null),
      ]);
      setConnected(health?.status === 'healthy');
      if (root?.version) setVersion(root.version);
    } catch {
      setConnected(false);
    } finally {
      setChecking(false);
    }
  }, []);

  useEffect(() => {
    check();
    const id = setInterval(check, pollIntervalMs);
    return () => clearInterval(id);
  }, [check, pollIntervalMs]);

  return { connected, checking, version, recheck: check };
}
