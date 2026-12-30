'use client';

import { ChevronLeft } from 'lucide-react';
import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { useTransition } from 'react';

import type { Feature } from '@/entities/feature';
import type { MemberPage } from '@/entities/member';
import {
  isFiltered,
  updatesPath,
  type UpdateFilters,
  type UpdateMap,
  type UpdatePage,
} from '@/entities/update';
import { isPlainClick } from '@/shared/lib/plain-click';
import {
  pushSearchParams,
  withSearchParams,
  type SearchChange,
} from '@/shared/lib/search-param';
import { IconButton } from '@/shared/ui/action/IconButton';
import { PanelButton } from '@/shared/ui/action/PanelButton';
import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { PageBody, SiteHeader } from '@/widgets/app-shell';
import { useUpdateMaps } from '../model/use-update-maps';
import { ActiveFilters } from './ActiveFilters';
import { PostLink } from './PostLink';
import { UpdateFeed } from './UpdateFeed';
import { UpdateMapView } from './UpdateMapView';
import { UpdateTools } from './UpdateTools';
import styles from './updates.module.css';

function stepsIntoMap(): number {
  return Number(window.history.state?.mapSteps) || 0;
}

export function UpdatesView({
  organizationId,
  personId,
  mcpUrl,
  today,
  filters,
  first,
  features,
  members,
  opened,
}: {
  organizationId: string;
  personId: string;
  mcpUrl: string;
  today: string;
  filters: UpdateFilters;
  first: UpdatePage;
  features: Feature[];
  members: MemberPage;
  opened: UpdateMap | null;
}) {
  const router = useRouter();
  const params = useSearchParams();
  const [filtering, startFiltering] = useTransition();
  const { maps, readingId, shownId, read, retry } = useUpdateMaps(
    organizationId,
    params.get('open'),
    opened,
  );
  const shown = shownId ? maps.get(shownId) : undefined;
  const map = typeof shown === 'object' ? shown : null;
  const here = `/updates?${params.toString()}`;
  const feedHref = withSearchParams(here, { open: null });

  function pick(change: SearchChange) {
    const href = withSearchParams(here, change);
    startFiltering(() => router.replace(href, { scroll: false }));
  }

  function walk(updateId: string) {
    pushSearchParams({ open: updateId }, { mapSteps: stepsIntoMap() + 1 });
  }

  function showFeed() {
    pushSearchParams({ open: null });
  }

  function goBack() {
    if (stepsIntoMap() > 0) window.history.back();
    else showFeed();
  }

  return (
    <>
      {shownId ? (
        <SiteHeader
          back={
            <IconButton label="Back" onClick={goBack}>
              <ChevronLeft aria-hidden="true" />
            </IconButton>
          }
          title={
            <>
              <Link
                className={styles.crumb}
                href={feedHref}
                prefetch={false}
                onClick={(event) => {
                  if (!isPlainClick(event)) return;
                  event.preventDefault();
                  showFeed();
                }}
              >
                Updates
              </Link>
              {map && (
                <>
                  <span className={styles.slash} aria-hidden="true">
                    /
                  </span>
                  {map.update.feature.name}
                </>
              )}
            </>
          }
          actions={
            map && (
              <PostLink
                key={map.update.id}
                organizationId={organizationId}
                update={map.update}
                today={today}
                place="map"
              />
            )
          }
        />
      ) : (
        <SiteHeader
          title="Updates"
          actions={
            (first.updates.length > 0 || isFiltered(filters)) && (
              <UpdateTools
                organizationId={organizationId}
                personId={personId}
                filters={filters}
                features={features}
                members={members}
                onChange={pick}
              />
            )
          }
        />
      )}
      <PageBody flush layout="workspace">
        <div className={styles.views} data-fill>
          <UpdateFeed
            key={updatesPath(organizationId, filters)}
            organizationId={organizationId}
            personId={personId}
            mcpUrl={mcpUrl}
            today={today}
            filters={filters}
            first={first}
            maps={maps}
            readingId={readingId}
            covered={shownId !== null}
            tags={
              <div aria-busy={filtering || undefined}>
                <ActiveFilters
                  personId={personId}
                  filters={filters}
                  features={features}
                  members={members}
                  first={first}
                  onChange={pick}
                />
              </div>
            }
            onRead={read}
            onOpenMap={walk}
          />
          {map && (
            <UpdateMapView
              personId={personId}
              map={map}
              hrefOf={(open) => withSearchParams(here, { open })}
              onWalk={walk}
            />
          )}
          {shown === 'gone' && (
            <div className={styles.message}>
              <EmptyState
                title="This update isn’t here"
                description="The person who sent it may have deleted it."
              />
            </div>
          )}
          {shown === 'failed' && shownId && (
            <div className={styles.message}>
              <EmptyState
                title="Unable to load this update"
                action={
                  <PanelButton onClick={() => void retry(shownId)}>
                    Try again
                  </PanelButton>
                }
              />
            </div>
          )}
        </div>
      </PageBody>
    </>
  );
}
