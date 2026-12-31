import type { PostFilters } from '@/entities/post';
import { EmptyState } from '@/shared/ui/layout/EmptyState';

export function PostsEmpty({ filters }: { filters: PostFilters }) {
  if (filters.query)
    return <EmptyState title="No posts found" description="Try other words." />;
  if (filters.show === 'deleted') return <EmptyState title="Nothing deleted" />;
  return (
    <EmptyState
      title={filters.show ? 'No posts yet' : 'Nothing planned'}
      description="Press New post to start one."
    />
  );
}
