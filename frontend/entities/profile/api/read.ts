import 'server-only';

import { fetchAsPerson } from '@/shared/session';
import type { Profile, VoiceSample } from '../model/types';
import { profilePath, voiceSamplesPath } from './path';

export function readProfile(organizationId: string): Promise<Profile> {
  return fetchAsPerson(profilePath(organizationId));
}

export async function readVoiceSamples(
  organizationId: string,
): Promise<VoiceSample[]> {
  const { voice_samples } = await fetchAsPerson<{
    voice_samples: VoiceSample[];
  }>(voiceSamplesPath(organizationId));
  return voice_samples;
}
