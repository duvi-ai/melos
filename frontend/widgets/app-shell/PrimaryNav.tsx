'use client';

import { usePathname } from 'next/navigation';

import styles from './AppShell.module.css';
import { isEntryPath, NAV } from './nav';
import { NavLink } from './NavLink';

export function PrimaryNav() {
  const pathname = usePathname();

  return (
    <nav className={styles.nav} aria-label="Primary">
      {NAV.map((group) => (
        <ul
          key={group.entries[0].href}
          className={styles.group}
          aria-label={group.label ?? undefined}
        >
          {group.label && (
            <li className={styles.groupLabel} aria-hidden="true">
              {group.label}
            </li>
          )}
          {group.entries.map(({ label, href, Icon }) => (
            <li key={href}>
              <NavLink
                href={href}
                label={label}
                Icon={Icon}
                active={isEntryPath(pathname, href)}
              />
            </li>
          ))}
        </ul>
      ))}
    </nav>
  );
}
