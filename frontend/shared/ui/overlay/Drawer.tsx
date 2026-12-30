'use client';

import { X } from 'lucide-react';
import {
  useEffect,
  useId,
  useLayoutEffect,
  useRef,
  useState,
  type ReactNode,
} from 'react';
import { ConfirmDialog } from './ConfirmDialog';
import { useDialog } from './use-dialog';
import styles from './Drawer.module.css';

const FOCUSABLE =
  'a[href], button:not(:disabled), input:not(:disabled), select:not(:disabled), textarea:not(:disabled), [tabindex]:not([tabindex="-1"])';

export function Drawer({
  open,
  title,
  description,
  size = 'standard',
  flush = false,
  dirty = false,
  onClose,
  footer,
  children,
}: {
  open: boolean;
  title: string;
  description?: string;
  size?: 'narrow' | 'standard' | 'wide';
  flush?: boolean;
  dirty?: boolean;
  onClose: () => void;
  footer?: ReactNode;
  children: ReactNode;
}) {
  const ref = useDialog(open, true, false);
  const [discarding, setDiscarding] = useState(false);

  function requestClose() {
    if (dirty) setDiscarding(true);
    else onClose();
  }
  const panelRef = useRef<HTMLElement>(null);

  useEffect(() => {
    if (!open) return;
    function onKeyDown(event: KeyboardEvent) {
      if (event.key !== 'Tab') return;
      const panel = panelRef.current;
      if (!panel) return;
      const targets = Array.from(
        panel.querySelectorAll<HTMLElement>(FOCUSABLE),
      ).filter((node) => node.getClientRects().length > 0);
      const first = targets[0];
      const last = targets[targets.length - 1];
      if (!first || !last) return;
      const active = document.activeElement;
      if (event.shiftKey && (active === first || active === ref.current)) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && active === last) {
        event.preventDefault();
        first.focus();
      }
    }
    document.addEventListener('keydown', onKeyDown);
    return () => document.removeEventListener('keydown', onKeyDown);
  }, [open, ref]);

  useLayoutEffect(() => {
    const dialog = ref.current;
    const workspace = dialog?.closest('[data-workspace]');
    if (!open || !dialog || !workspace) return;
    const update = () => {
      const bounds = workspace.getBoundingClientRect();
      dialog.style.setProperty('--drawer-top', `${bounds.top}px`);
      dialog.style.setProperty(
        '--drawer-right',
        `${window.innerWidth - bounds.right}px`,
      );
      dialog.style.setProperty('--drawer-height', `${bounds.height}px`);
      dialog.style.setProperty('--drawer-available-width', `${bounds.width}px`);
    };
    update();
    const observer = new ResizeObserver(update);
    observer.observe(workspace);
    window.addEventListener('resize', update);
    return () => {
      observer.disconnect();
      window.removeEventListener('resize', update);
    };
  }, [open, ref]);
  const titleId = useId();
  const descriptionId = useId();
  return (
    <dialog
      ref={ref}
      className={styles.root}
      data-size={size}
      aria-labelledby={titleId}
      aria-describedby={description ? descriptionId : undefined}
      tabIndex={-1}
      onKeyDown={(event) => {
        if (
          event.target instanceof Element &&
          event.target.closest('dialog') !== event.currentTarget
        )
          return;
        if (
          event.key === 'Escape' &&
          !document.querySelector(':popover-open')
        ) {
          event.preventDefault();
          requestClose();
        }
      }}
    >
      <button
        className={styles.backdrop}
        type="button"
        tabIndex={-1}
        onClick={requestClose}
        aria-label="Close drawer"
      />
      <section className={styles.panel} ref={panelRef}>
        <header className={styles.head}>
          <div className={styles.headMain}>
            <h2 id={titleId}>{title}</h2>
            {description && <p id={descriptionId}>{description}</p>}
          </div>
          <button
            className={styles.close}
            type="button"
            onClick={requestClose}
            aria-label="Close"
          >
            <X size={16} aria-hidden="true" />
          </button>
        </header>
        <div className={styles.body} data-flush={flush || undefined}>
          {children}
        </div>
        {footer && <footer className={styles.foot}>{footer}</footer>}
      </section>
      <ConfirmDialog
        open={discarding}
        title="Discard your changes?"
        description="Anything you changed here will be lost."
        confirmLabel="Discard changes"
        cancelLabel="Keep editing"
        onConfirm={() => {
          setDiscarding(false);
          onClose();
        }}
        onCancel={() => setDiscarding(false)}
      />
    </dialog>
  );
}
