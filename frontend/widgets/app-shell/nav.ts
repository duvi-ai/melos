import {
  Activity,
  CalendarDays,
  Plug,
  Rocket,
  SlidersHorizontal,
  SquarePen,
  UserRound,
  Users,
  type LucideIcon,
} from 'lucide-react';

export type NavEntry = { label: string; href: string; Icon: LucideIcon };

export type NavGroup = { label: string | null; entries: NavEntry[] };

export const NAV: readonly NavGroup[] = [
  {
    label: null,
    entries: [
      { label: 'Write', href: '/write', Icon: SquarePen },
      { label: 'Calendar', href: '/calendar', Icon: CalendarDays },
      { label: 'Launches', href: '/launches', Icon: Rocket },
      { label: 'Updates', href: '/updates', Icon: Activity },
    ],
  },
  {
    label: 'You',
    entries: [
      { label: 'Profile', href: '/profile', Icon: UserRound },
      { label: 'Connections', href: '/connections', Icon: Plug },
    ],
  },
  {
    label: 'Organization',
    entries: [
      { label: 'People', href: '/people', Icon: Users },
      { label: 'Settings', href: '/settings', Icon: SlidersHorizontal },
    ],
  },
];

export function isEntryPath(pathname: string, href: string): boolean {
  return pathname === href || pathname.startsWith(`${href}/`);
}
