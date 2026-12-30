'use client';

import { useState, type ReactNode } from 'react';

import { SettingAdd, SettingItem } from '@/shared/ui/layout/SettingsSection';
import { OverlayPresence } from '@/shared/ui/overlay/OverlayPresence';
import { TextDialog, type TextItem, type TextKind } from './TextDialog';

export function TextItems({
  kind,
  items,
  most,
  addLabel,
}: {
  kind: TextKind;
  items: TextItem[];
  most: number;
  addLabel: string;
}) {
  return (
    <>
      {items.map((item) => (
        <Opener key={item.id} kind={kind} item={item}>
          {(open) => (
            <SettingItem onClick={open}>
              {item.text.replace(/\n+/g, '\n')}
            </SettingItem>
          )}
        </Opener>
      ))}
      {items.length < most && (
        <Opener kind={kind} item={null}>
          {(open) => <SettingAdd onClick={open}>{addLabel}</SettingAdd>}
        </Opener>
      )}
    </>
  );
}

function Opener({
  kind,
  item,
  children,
}: {
  kind: TextKind;
  item: TextItem | null;
  children: (open: () => void) => ReactNode;
}) {
  const [open, setOpen] = useState(false);

  return (
    <>
      {children(() => setOpen(true))}
      <OverlayPresence>
        {open && (
          <TextDialog kind={kind} item={item} onClose={() => setOpen(false)} />
        )}
      </OverlayPresence>
    </>
  );
}
