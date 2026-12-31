import type { MemberPage } from './types';

export function personLabel(
  id: string,
  personId: string,
  { members }: MemberPage,
  seen: { person: { id: string; name: string } }[],
): string {
  if (id === personId) return 'You';
  return (
    members.find(({ user_id }) => user_id === id)?.name ??
    seen.find(({ person }) => person.id === id)?.person.name ??
    'One person'
  );
}
