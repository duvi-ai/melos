'use client';

import { useCallback, useEffect, useState } from 'react';

import { updateMapPath, type UpdateMap } from '@/entities/update';
import { useSignal } from '@/features/live-updates';
import { isApiError } from '@/shared/api/api-error';
import { apiFetch } from '@/shared/api/browser';

export type ReadMap = UpdateMap | 'gone' | 'failed';

export function useUpdateMaps(
  organizationId: string,
  openId: string | null,
  opened: UpdateMap | null,
) {
  const [maps, setMaps] = useState<ReadonlyMap<string, ReadMap>>(
    () => new Map(opened ? [[opened.update.id, opened]] : []),
  );
  const [readingId, setReadingId] = useState<string | null>(null);
  const [shownId, setShownId] = useState(openId);

  const load = useCallback(
    async (updateId: string) => {
      const settle = (read: ReadMap) =>
        setMaps((before) =>
          read === 'failed' && typeof before.get(updateId) === 'object'
            ? before
            : new Map(before).set(updateId, read),
        );
      try {
        settle(
          await apiFetch<UpdateMap>(updateMapPath(organizationId, updateId)),
        );
      } catch (error) {
        settle(isApiError(error) && error.status === 404 ? 'gone' : 'failed');
      }
    },
    [organizationId],
  );

  const readAhead = useCallback(
    async (updateId: string) => {
      const map = await apiFetch<UpdateMap>(
        updateMapPath(organizationId, updateId),
      ).catch(() => null);
      if (map) setMaps((before) => new Map(before).set(updateId, map));
    },
    [organizationId],
  );

  useEffect(() => {
    if (openId) void load(openId);
  }, [openId, load]);

  useEffect(() => {
    if (readingId) void load(readingId);
  }, [readingId, load]);

  function refresh() {
    new Set([openId, readingId]).forEach((id) => {
      if (id) void load(id);
    });
  }
  useSignal('update', refresh);
  useSignal('post', refresh);

  if (shownId !== openId && (!openId || !shownId || maps.has(openId)))
    setShownId(openId);

  return {
    maps,
    readingId,
    shownId,
    read: setReadingId,
    readAhead: (updateId: string) => {
      if (!maps.has(updateId)) void readAhead(updateId);
    },
    retry: load,
  };
}
