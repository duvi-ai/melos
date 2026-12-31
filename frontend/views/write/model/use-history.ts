'use client';

import { useCallback, useEffect, useState } from 'react';

import { historyPath, type HistoryPage } from '@/entities/post';
import { apiFetch } from '@/shared/api/browser';

export function useHistory(
  organizationId: string,
  postId: string,
  first: HistoryPage | null,
  own: boolean,
  open: boolean,
) {
  const [page, setPage] = useState(first);
  const [failed, setFailed] = useState(false);
  const wanted = own && (open || !page);

  const load = useCallback(
    () =>
      apiFetch<HistoryPage>(historyPath(organizationId, postId)).then(
        (read) => {
          setPage(read);
          setFailed(false);
        },
        () => setFailed(true),
      ),
    [organizationId, postId],
  );

  useEffect(() => {
    if (wanted) void load();
  }, [wanted, load]);

  return {
    page,
    failed,
    retry: () => {
      setFailed(false);
      void load();
    },
  };
}
