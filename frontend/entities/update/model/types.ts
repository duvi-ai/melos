import type { CursorPage } from '@/shared/api/cursor';

export type UpdatePerson = {
  id: string;
  name: string;
};

export type UpdateFeature = {
  id: string;
  name: string;
};

export type UpdateItem = {
  id: string;
  person: UpdatePerson;
  feature: UpdateFeature;
  headline: string;
  detail: string;
  created_at: string;
};

export type UpdatePage = CursorPage & {
  updates: UpdateItem[];
};

export type FeatureItem = {
  id: string;
  name: string;
};

export type FeatureList = {
  features: FeatureItem[];
};

export type DaysFilter = 'all' | '7' | '30' | '90';

export type UpdateFilters = {
  query: string;
  featureId: string;
  userId: string;
  days: DaysFilter;
  fromDay: string | null;
};
