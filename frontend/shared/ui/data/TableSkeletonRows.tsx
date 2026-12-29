import { SkeletonText } from '@/shared/ui/status/SkeletonText';
import type { TableColumn, TableColumnType } from './DataTable';
import styles from './data-table.module.css';

const WIDTHS: Record<TableColumnType, string> = {
  name: '9rem',
  number: '2.5rem',
  date: '7.5rem',
  label: '5rem',
  status: '4.5rem',
  short: '3rem',
  text: '10rem',
  open: '1rem',
  actions: '1.75rem',
};

export function TableSkeletonRows({
  columns,
  rows,
  twoLine,
}: {
  columns: readonly TableColumn[];
  rows: number;
  twoLine?: boolean;
}) {
  return Array.from({ length: rows }, (_, row) => (
    <tr key={`skeleton-${row}`} aria-hidden="true">
      {columns.map((column) => (
        <td
          key={column.key}
          className={column.type === 'number' ? styles.num : undefined}
        >
          <span
            className={
              column.type === 'number' ? styles.skeletonEnd : undefined
            }
          >
            <SkeletonText width={WIDTHS[column.type]} size="small" />
          </span>
          {twoLine && column.type === 'name' && (
            <SkeletonText width="13rem" size="meta" />
          )}
        </td>
      ))}
    </tr>
  ));
}
