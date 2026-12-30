import 'server-only';

import { fetchAsPerson } from '@/shared/session';
import type { Note } from '../model/types';
import { notesPath } from './path';

export async function readNotes(organizationId: string): Promise<Note[]> {
  const { notes } = await fetchAsPerson<{ notes: Note[] }>(
    notesPath(organizationId),
  );
  return notes;
}
