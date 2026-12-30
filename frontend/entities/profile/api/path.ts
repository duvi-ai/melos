export function profilePath(organizationId: string): string {
  return `/organizations/${organizationId}/profile`;
}

export function voiceSamplesPath(organizationId: string): string {
  return `/organizations/${organizationId}/voice-samples`;
}
