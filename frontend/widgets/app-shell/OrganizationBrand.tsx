import styles from './AppShell.module.css';

export function OrganizationBrand({ name }: { name: string }) {
  return (
    <span className={styles.orgBrand} title={name}>
      <span className={styles.orgTile} aria-hidden="true">
        {name.trim().charAt(0).toUpperCase()}
      </span>
      <span className={styles.switcherName}>{name}</span>
    </span>
  );
}
