'use client';

import { createContext, useContext, useEffect } from 'react';

export type ChatAbout = { postId: string; topic: string };

type ChatState = {
  open: boolean;
  setOpen: (open: boolean) => void;
  toggle: () => void;
  about: ChatAbout | null;
  setAbout: (about: ChatAbout | null) => void;
};

export const CHAT_TOGGLE_ID = 'chat-toggle';
export const CHAT_PANEL_ID = 'chat-panel';

export const ChatContext = createContext<ChatState | null>(null);

export function useChat() {
  const context = useContext(ChatContext);
  if (!context) throw new Error('useChat must be used inside ChatContext');
  return context;
}

export function useChatAbout(postId: string, topic: string) {
  const { setAbout } = useChat();

  useEffect(() => {
    setAbout({ postId, topic });
    return () => setAbout(null);
  }, [setAbout, postId, topic]);
}
