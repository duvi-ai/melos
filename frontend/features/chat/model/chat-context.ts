'use client';

import { createContext, useContext } from 'react';

type ChatState = {
  open: boolean;
  setOpen: (open: boolean) => void;
  toggle: () => void;
};

export const CHAT_TOGGLE_ID = 'chat-toggle';
export const CHAT_PANEL_ID = 'chat-panel';

export const ChatContext = createContext<ChatState | null>(null);

export function useChat() {
  const context = useContext(ChatContext);
  if (!context) throw new Error('useChat must be used inside ChatContext');
  return context;
}
