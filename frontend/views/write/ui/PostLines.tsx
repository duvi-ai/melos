import { SkeletonText } from '@/shared/ui/status/SkeletonText';

const LINES = ['90%', '96%', '72%', '94%', '48%'];

export function PostLines() {
  return LINES.map((width) => <SkeletonText key={width} width={width} />);
}
