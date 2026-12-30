import {
  Activity,
  ArrowRight,
  SquarePen,
  UserRound,
  type LucideIcon,
} from 'lucide-react';

import type { Member } from '@/entities/member';
import { topicOf, type PostRow } from '@/entities/post';
import type { Update } from '@/entities/update';
import { withSearchParams } from '@/shared/lib/search-param';
import { NAV } from './nav';

export type SearchItem = {
  id: string;
  kind: 'page' | 'post' | 'update' | 'person' | 'all';
  label: string;
  hint: string;
  href: string;
};

export type SearchGroup = { label: string; items: SearchItem[] };

const KIND_ICONS: Record<SearchItem['kind'], LucideIcon> = {
  page: ArrowRight,
  post: SquarePen,
  update: Activity,
  person: UserRound,
  all: ArrowRight,
};

const PAGE_WORDS: Record<string, string> = {
  '/write': 'posts drafts editor',
  '/calendar': 'plan days schedule',
  '/updates': 'feed work map',
  '/profile': 'voice name time zone account',
  '/connections': 'agents keys mcp',
  '/people': 'members team invites',
  '/settings': 'organization',
};

const PAGES = NAV.flatMap(({ entries }) => entries);

export function iconOf({ kind, href }: SearchItem): LucideIcon {
  const page = kind === 'page' && PAGES.find((entry) => entry.href === href);
  return page ? page.Icon : KIND_ICONS[kind];
}

export function pageItems(text: string): SearchItem[] {
  const wanted = wordsOf(text);
  return PAGES.filter(({ label, href }) => {
    const words = wordsOf(`${label} ${PAGE_WORDS[href] ?? ''}`);
    return wanted.every((want) => words.some((word) => word.startsWith(want)));
  }).map(({ label, href }) => ({
    id: `page:${href}`,
    kind: 'page',
    label,
    hint: '',
    href,
  }));
}

export function postItem(post: PostRow, personId: string): SearchItem {
  const own = post.person.id === personId;
  return {
    id: `post:${post.id}`,
    kind: 'post',
    label: topicOf(post),
    hint: own ? 'You' : post.person.name,
    href: withSearchParams('/write', {
      who: own ? null : 'everyone',
      post: post.id,
    }),
  };
}

export function updateItem(update: Update, personId: string): SearchItem {
  return {
    id: `update:${update.id}`,
    kind: 'update',
    label: update.headline,
    hint: update.person.id === personId ? 'You' : update.person.name,
    href: withSearchParams('/updates', { open: update.id }),
  };
}

export function personItem(member: Member): SearchItem {
  return {
    id: `person:${member.user_id}`,
    kind: 'person',
    label: member.name || member.email,
    hint: member.job_title,
    href: withSearchParams('/people', { q: member.email }),
  };
}

export function allItem(
  label: string,
  path: string,
  query: string,
): SearchItem {
  return {
    id: `all:${path}`,
    kind: 'all',
    label,
    hint: '',
    href: withSearchParams(path, { q: query }),
  };
}

export function wordsOf(text: string): string[] {
  return text.toLowerCase().split(/\s+/).filter(Boolean);
}

export function matchRange(
  label: string,
  text: string,
): [number, number] | null {
  const lower = label.toLowerCase();
  if (lower.length !== label.length) return null;
  for (const word of wordsOf(text)) {
    const at = lower.indexOf(word);
    if (at >= 0) return [at, at + word.length];
  }
  return null;
}
