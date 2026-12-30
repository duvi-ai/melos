import 'server-only';

import { fetchAsPerson } from '@/shared/session';
import type { Feature } from '../model/types';

export async function readFeatures(organizationId: string): Promise<Feature[]> {
  const { features } = await fetchAsPerson<{ features: Feature[] }>(
    `/organizations/${organizationId}/features`,
  );
  return features;
}
