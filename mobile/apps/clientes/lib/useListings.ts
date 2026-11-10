import { useEffect, useState } from 'react';

export type Listings<T> = T[] | 'loading' | 'error';

export function useListings<T>(load: () => Promise<T[]>) {
  const [attempt, setAttempt] = useState(0);
  const [result, setResult] = useState<{ load: typeof load; attempt: number; rows: T[] | 'error' }>();

  useEffect(() => {
    let active = true;
    load().then(
      rows => { if (active) setResult({ load, attempt, rows }); },
      () => { if (active) setResult({ load, attempt, rows: 'error' }); },
    );
    return () => { active = false; };
  }, [load, attempt]);

  const rows: Listings<T> = result?.load === load && result.attempt === attempt ? result.rows : 'loading';
  return { rows, retry: () => setAttempt(current => current + 1) };
}
