import type { ReactNode } from 'react';

import { TableCaption } from './TableCaption';
import styles from './data-table.module.css';

export type TableColumnType =
  | 'name'
  | 'number'
  | 'date'
  | 'label'
  | 'status'
  | 'short'
  | 'text'
  | 'open'
  | 'actions';

export type TableColumn = {
  key: string;
  label: string;
  type: TableColumnType;
  title?: string;
  icon?: ReactNode;
};

const WIDTHS: Record<Exclude<TableColumnType, 'name'>, string> = {
  number: '6.5rem',
  date: '9rem',
  label: '8rem',
  status: '8rem',
  short: '5.5rem',
  text: '14rem',
  open: '2.5rem',
  actions: '6.5rem',
};

const UNLABELLED: readonly TableColumnType[] = ['open', 'actions'];

export const OPEN_COLUMN: TableColumn = {
  key: 'open',
  label: 'Open',
  type: 'open',
};

const NAME_MIN_WIDTH = '12rem';
const NAME_FIT_WIDTH = 'clamp(9rem, 20cqi, 18rem)';
const HEADER_INSET = '2rem';

function widthOf(
  { type, label }: TableColumn,
  fit: boolean | undefined,
): string | null {
  if (type === 'name') return fit ? NAME_FIT_WIDTH : null;
  if (type === 'open' && fit) return null;
  if (UNLABELLED.includes(type)) return WIDTHS[type];
  return `max(${WIDTHS[type]}, calc(${label.length}ch + ${HEADER_INSET}))`;
}

export function DataTable({
  columns,
  caption,
  twoLine,
  fit,
  children,
}: {
  columns: readonly TableColumn[];
  caption?: string;
  twoLine?: boolean;
  fit?: boolean;
  children: ReactNode;
}) {
  const widths = columns.map((column) => widthOf(column, fit));
  const fixed = widths.filter((width) => width !== null);
  const minWidth = `calc(${[
    ...(fixed.length < widths.length
      ? [fit ? WIDTHS.open : NAME_MIN_WIDTH]
      : []),
    ...fixed,
  ].join(' + ')})`;

  return (
    <div className={styles.scroller}>
      <table
        className={styles.table}
        data-two-line={twoLine || undefined}
        style={{ minWidth }}
      >
        {caption && <TableCaption>{caption}</TableCaption>}
        <colgroup>
          {columns.map((column, index) => (
            <col
              key={column.key}
              style={widths[index] ? { width: widths[index] } : undefined}
            />
          ))}
        </colgroup>
        <thead>
          <tr>
            {columns.map((column) => (
              <th
                key={column.key}
                scope="col"
                className={column.type === 'number' ? styles.num : undefined}
                data-hint={column.title}
              >
                {UNLABELLED.includes(column.type) ? (
                  <span className={styles.srOnly}>{column.label}</span>
                ) : column.icon ? (
                  <span className={styles.iconLabel}>
                    {column.label}
                    {column.icon}
                  </span>
                ) : (
                  column.label
                )}
              </th>
            ))}
          </tr>
        </thead>
        {children}
      </table>
    </div>
  );
}
