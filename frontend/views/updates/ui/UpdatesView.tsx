'use client';

import { useRouter, useSearchParams } from 'next/navigation';
import { useEffect, useMemo, useRef, useState, useTransition } from 'react';

import type { Member } from '@/entities/session';
import type {
  DaysFilter,
  FeatureItem,
  UpdateFilters,
  UpdateItem,
  UpdatePage,
} from '@/entities/update';
import { useSignal } from '@/features/live-updates';
import { apiFetch } from '@/shared/api/browser';
import { cursorQuery } from '@/shared/api/cursor';
import { calendarDay, parseTimestamp } from '@/shared/lib/calendar';
import { coalesce } from '@/shared/lib/coalesce';
import { nameInitials } from '@/shared/lib/initials';
import { useDisplayTimeZone } from '@/shared/lib/use-clock';
import { useCursorPage } from '@/shared/lib/use-cursor-page';
import { useWrite } from '@/shared/lib/use-write';
import { Button } from '@/shared/ui/action/Button';
import { LinkButton } from '@/shared/ui/action/LinkButton';
import { DateTime } from '@/shared/ui/data/DateTime';
import { DayDivider } from '@/shared/ui/data/DayDivider';
import { ListMore } from '@/shared/ui/data/ListMore';
import { SearchField } from '@/shared/ui/data/SearchField';
import { FilterSelect } from '@/shared/ui/field/FilterSelect';
import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { ConfirmDialog } from '@/shared/ui/overlay/ConfirmDialog';
import { Drawer } from '@/shared/ui/overlay/Drawer';
import { Badge } from '@/shared/ui/status/Badge';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import styles from './UpdatesView.module.css';

const PAGE_LIMIT = 25;
const SCROLL_THRESHOLD_PX = 120;

const DAYS_OPTIONS: readonly { value: DaysFilter; label: string }[] = [
  { value: 'all', label: 'All time' },
  { value: '7', label: 'Last 7 days' },
  { value: '30', label: 'Last 30 days' },
  { value: '90', label: 'Last 90 days' },
];

function findScrollParent(node: HTMLElement | null): HTMLElement | null {
  let current = node?.parentElement ?? null;
  while (current) {
    const style = window.getComputedStyle(current);
    if (
      (style.overflowY === 'auto' || style.overflowY === 'scroll') &&
      current.scrollHeight > current.clientHeight
    ) {
      return current;
    }
    current = current.parentElement;
  }
  return null;
}

function buildFilterUrl(
  baseParams: URLSearchParams,
  changes: Record<string, string | null>,
): string {
  const next = new URLSearchParams(baseParams.toString());
  for (const [key, value] of Object.entries(changes)) {
    if (value) next.set(key, value);
    else next.delete(key);
  }
  const search = next.toString();
  return search ? `/updates?${search}` : '/updates';
}

export function UpdatesView({
  organizationId,
  currentUserId,
  firstPage,
  features,
  members,
  filters,
  initialOpenUpdate,
  openId,
}: {
  organizationId: string;
  currentUserId: string;
  firstPage: UpdatePage;
  features: FeatureItem[];
  members: Member[];
  filters: UpdateFilters;
  initialOpenUpdate: UpdateItem | null;
  openId: string | null;
}) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const timeZone = useDisplayTimeZone();
  const rootRef = useRef<HTMLDivElement>(null);
  const [navPending, startTransition] = useTransition();
  const [newCount, setNewCount] = useState(0);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const deleteWrite = useWrite();

  const buildApiPath = (cursor?: string) =>
    `/organizations/${encodeURIComponent(organizationId)}/updates${cursorQuery({
      limit: PAGE_LIMIT,
      cursor,
      params: {
        query: filters.query || undefined,
        feature_id: filters.featureId || undefined,
        user_id: filters.userId || undefined,
        from: filters.fromDay || undefined,
      },
    })}`;

  const page = useCursorPage<UpdateItem, UpdatePage>({
    first: firstPage,
    select: (data) => data.updates,
    identify: (item) => item.id,
    path: buildApiPath,
    fallbackError: 'Unable to load updates. Try again.',
  });

  const latestRef = useRef({
    items: page.items,
    buildApiPath,
    revalidate: page.revalidate,
  });
  useEffect(() => {
    latestRef.current = {
      items: page.items,
      buildApiPath,
      revalidate: page.revalidate,
    };
  });

  const checkNewRef = useRef<(() => void) | null>(null);
  useEffect(() => {
    checkNewRef.current = coalesce(async () => {
      const scroller = findScrollParent(rootRef.current);
      const scrollTop = scroller ? scroller.scrollTop : window.scrollY;
      if (scrollTop <= SCROLL_THRESHOLD_PX) {
        setNewCount(0);
        latestRef.current.revalidate();
        return;
      }
      try {
        const fresh = await apiFetch<UpdatePage>(
          latestRef.current.buildApiPath(),
        );
        const shownIds = new Set(
          latestRef.current.items.map((item) => item.id),
        );
        const unseen = fresh.updates.filter(
          (item) => !shownIds.has(item.id),
        ).length;
        if (unseen > 0) setNewCount(unseen);
      } catch {
        return;
      }
    });
    return () => {
      checkNewRef.current = null;
    };
  }, []);

  useSignal('update', () => {
    checkNewRef.current?.();
  });

  function showNewUpdates() {
    setNewCount(0);
    const scroller = findScrollParent(rootRef.current);
    if (scroller) scroller.scrollTo({ top: 0, behavior: 'smooth' });
    else window.scrollTo({ top: 0, behavior: 'smooth' });
    page.revalidate();
  }

  function applyFilter(changes: Record<string, string | null>) {
    setNewCount(0);
    const href = buildFilterUrl(searchParams, { ...changes, open: null });
    startTransition(() => router.replace(href, { scroll: false }));
  }

  function openUpdate(updateId: string) {
    deleteWrite.touch();
    const href = buildFilterUrl(searchParams, { open: updateId });
    startTransition(() => router.push(href, { scroll: false }));
  }

  function closeUpdate() {
    setConfirmDelete(false);
    deleteWrite.touch();
    const href = buildFilterUrl(searchParams, { open: null });
    startTransition(() => router.push(href, { scroll: false }));
  }

  const activeUpdate = useMemo(() => {
    if (!openId) return null;
    const fromList = page.items.find((item) => item.id === openId);
    if (fromList) return fromList;
    if (initialOpenUpdate && initialOpenUpdate.id === openId) {
      return initialOpenUpdate;
    }
    return null;
  }, [openId, page.items, initialOpenUpdate]);

  async function onDeleteActive() {
    if (!activeUpdate) return;
    const targetId = activeUpdate.id;
    const result = await deleteWrite.run(
      () =>
        apiFetch(
          `/organizations/${encodeURIComponent(organizationId)}/updates/${encodeURIComponent(targetId)}`,
          { method: 'DELETE' },
        ),
      'Unable to delete this update. Try again.',
    );
    if (result.ok) {
      page.update((items) => items.filter((item) => item.id !== targetId));
      closeUpdate();
    }
  }

  const groups = useMemo(() => {
    const out: { dayKey: string; firstAt: number; items: UpdateItem[] }[] = [];
    for (const item of page.items) {
      const date = parseTimestamp(item.created_at);
      if (Number.isNaN(date.getTime())) continue;
      const key = calendarDay(date, timeZone);
      const last = out[out.length - 1];
      if (last && last.dayKey === key) {
        last.items.push(item);
      } else {
        out.push({ dayKey: key, firstAt: date.getTime(), items: [item] });
      }
    }
    return out;
  }, [page.items, timeZone]);

  const hasFilters = Boolean(
    filters.query ||
    filters.featureId ||
    filters.userId ||
    filters.days !== 'all',
  );
  const showToolbar = page.items.length > 0 || hasFilters;
  const showPersonFilter = members.length > 1 || Boolean(filters.userId);
  const showFeatureFilter = features.length > 0 || Boolean(filters.featureId);

  return (
    <>
      <SiteHeader title="Updates" />
      <PageBody layout="settings">
        <div
          ref={rootRef}
          className={styles.root}
          aria-busy={navPending || undefined}
        >
          {showToolbar && (
            <div className={styles.toolbar}>
              <div className={styles.search}>
                <SearchField label="Search updates" />
              </div>
              <div className={styles.filters}>
                {showFeatureFilter && (
                  <FilterSelect
                    boxed
                    aria-label="Filter by feature"
                    value={filters.featureId}
                    onChange={(event) =>
                      applyFilter({ feature: event.target.value || null })
                    }
                  >
                    <option value="">All features</option>
                    {features.map((feature) => (
                      <option key={feature.id} value={feature.id}>
                        {feature.name}
                      </option>
                    ))}
                  </FilterSelect>
                )}
                {showPersonFilter && (
                  <FilterSelect
                    boxed
                    aria-label="Filter by person"
                    value={filters.userId}
                    onChange={(event) =>
                      applyFilter({ person: event.target.value || null })
                    }
                  >
                    <option value="">Everyone</option>
                    {members.map((member) => (
                      <option key={member.user_id} value={member.user_id}>
                        {member.name.trim() || member.email}
                      </option>
                    ))}
                  </FilterSelect>
                )}
                <FilterSelect
                  boxed
                  aria-label="Filter by days"
                  value={filters.days}
                  onChange={(event) =>
                    applyFilter({
                      days:
                        event.target.value === 'all'
                          ? null
                          : event.target.value,
                    })
                  }
                >
                  {DAYS_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </FilterSelect>
                {hasFilters && (
                  <Button
                    variant="quiet"
                    size="small"
                    onClick={() =>
                      applyFilter({
                        q: null,
                        feature: null,
                        person: null,
                        days: null,
                      })
                    }
                  >
                    Clear
                  </Button>
                )}
              </div>
            </div>
          )}

          {newCount > 0 && (
            <div className={styles.newBannerWrap} aria-live="polite">
              <Button variant="primary" size="small" onClick={showNewUpdates}>
                {newCount === 1 ? '1 new update' : `${newCount} new updates`}
              </Button>
            </div>
          )}

          {page.items.length === 0 ? (
            hasFilters ? (
              <EmptyState
                compact
                title="No updates match your filters"
                description="Try clearing search or widening the date range."
                action={
                  <Button
                    variant="secondary"
                    onClick={() =>
                      applyFilter({
                        q: null,
                        feature: null,
                        person: null,
                        days: null,
                      })
                    }
                  >
                    Clear filters
                  </Button>
                }
              />
            ) : (
              <EmptyState
                title="No updates yet"
                description="Finished work sent by your coding agents shows up here."
                action={
                  <LinkButton href="/connections" variant="primary">
                    Connect a coding agent
                  </LinkButton>
                }
              />
            )
          ) : (
            <div className={styles.feed}>
              {groups.map((group) => (
                <section key={group.dayKey} className={styles.dayGroup}>
                  <DayDivider at={group.firstAt} />
                  <div className={styles.rows}>
                    {group.items.map((item) => {
                      const personLabel = item.person.name.trim() || 'Unknown';
                      return (
                        <button
                          key={item.id}
                          type="button"
                          className={styles.row}
                          data-open={item.id === openId || undefined}
                          onClick={() => openUpdate(item.id)}
                        >
                          <span className={styles.initials} aria-hidden="true">
                            {nameInitials(personLabel)}
                          </span>
                          <span className={styles.rowBody}>
                            <span className={styles.headline}>
                              {item.headline}
                            </span>
                            <span className={styles.rowMeta}>
                              <span className={styles.personName}>
                                {personLabel}
                              </span>
                              <Badge>{item.feature.name}</Badge>
                            </span>
                          </span>
                          <span className={styles.time}>
                            <DateTime value={item.created_at} clock />
                          </span>
                        </button>
                      );
                    })}
                  </div>
                </section>
              ))}
              <ListMore
                more={page.cursor !== null}
                pending={page.pending}
                error={page.error}
                onMore={() => void page.loadMore()}
              />
            </div>
          )}
        </div>
      </PageBody>

      <Drawer
        open={activeUpdate !== null}
        title={activeUpdate?.feature.name ?? 'Update'}
        onClose={closeUpdate}
        footer={
          <div className={styles.drawerFooter}>
            {activeUpdate && activeUpdate.person.id === currentUserId ? (
              <Button
                variant="danger"
                size="small"
                onClick={() => {
                  deleteWrite.touch();
                  setConfirmDelete(true);
                }}
              >
                Delete update
              </Button>
            ) : (
              <span />
            )}
            <Button variant="secondary" size="small" onClick={closeUpdate}>
              Close
            </Button>
          </div>
        }
      >
        {activeUpdate && (
          <div className={styles.detailBody}>
            <h3 className={styles.detailHeadline}>{activeUpdate.headline}</h3>
            <div className={styles.detailMeta}>
              <span>{activeUpdate.person.name.trim() || 'Unknown'}</span>
              <DateTime value={activeUpdate.created_at} withTime />
              <Badge>{activeUpdate.feature.name}</Badge>
            </div>
            {activeUpdate.detail ? (
              <p className={styles.detailText}>{activeUpdate.detail}</p>
            ) : (
              <p className={styles.detailEmpty}>No extra detail provided.</p>
            )}
          </div>
        )}
      </Drawer>

      <ConfirmDialog
        open={confirmDelete && activeUpdate !== null}
        title="Delete update?"
        description="This removes the update from the organization feed."
        confirmLabel="Delete update"
        pending={deleteWrite.pending}
        error={deleteWrite.error}
        onConfirm={() => void onDeleteActive()}
        onCancel={() => setConfirmDelete(false)}
      />
    </>
  );
}
