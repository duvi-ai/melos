import { readCurrent } from '@/entities/session/server';
import { Melos } from '@/shared/ui/brand/Melos';
import { EmptyState } from '@/shared/ui/layout/EmptyState';
import { PageBody, SiteHeader } from '@/widgets/app-shell';

export default async function WritePage({
  searchParams,
}: {
  searchParams: Promise<{ welcome?: string }>;
}) {
  const arriving = (await searchParams).welcome !== undefined;
  const current = arriving ? await readCurrent() : null;

  return (
    <>
      <SiteHeader title="Write" />
      <PageBody>
        {current?.organization && (
          <Melos act="cheer" text={current.organization.name} />
        )}
        <EmptyState
          title="Posts aren't here yet"
          description="Your drafts and the editor will be on this page."
        />
      </PageBody>
    </>
  );
}
