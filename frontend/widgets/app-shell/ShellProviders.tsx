'use client';

import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from 'react';

import { ChatContext, type ChatAbout } from '@/features/chat';
import { useDrawerOpen } from '@/shared/ui/overlay/drawer-registry';
import { CHAT_COOKIE, persistShellState, SIDEBAR_COOKIE } from './cookies';
import { SearchContext } from './search-context';
import { NARROW, SidebarContext } from './sidebar-context';

const SIDEBAR_SHORTCUT = 'b';
const CHAT_SHORTCUT = 'j';
const SEARCH_SHORTCUT = 'k';

export function ShellProviders({
  defaultCollapsed,
  defaultChatOpen,
  children,
}: {
  defaultCollapsed: boolean;
  defaultChatOpen: boolean;
  children: ReactNode;
}) {
  const [collapsed, setCollapsed] = useState(defaultCollapsed);
  const [openMobile, setOpenMobile] = useState(false);
  const [chatOpen, setChatOpen] = useState(defaultChatOpen);
  const [chatAbout, setChatAbout] = useState<ChatAbout | null>(null);
  const [searchOpen, setSearchOpen] = useState(false);
  const collapsedRef = useRef(collapsed);
  const openMobileRef = useRef(openMobile);
  const chatOpenRef = useRef(chatOpen);
  const drawerOpen = useDrawerOpen();

  const showMobileSidebar = useCallback((next: boolean) => {
    openMobileRef.current = next;
    setOpenMobile(next);
  }, []);

  const showChat = useCallback(
    (next: boolean) => {
      if (chatOpenRef.current === next) return;
      chatOpenRef.current = next;
      setChatOpen(next);
      persistShellState(CHAT_COOKIE, next);
      if (next) showMobileSidebar(false);
    },
    [showMobileSidebar],
  );

  const toggleChat = useCallback(
    () => showChat(!chatOpenRef.current),
    [showChat],
  );

  const toggleSidebar = useCallback(() => {
    if (window.matchMedia(NARROW).matches) {
      showMobileSidebar(!openMobileRef.current);
      return;
    }
    const next = !collapsedRef.current;
    collapsedRef.current = next;
    setCollapsed(next);
    persistShellState(SIDEBAR_COOKIE, next);
  }, [showMobileSidebar]);

  const openSearch = useCallback(() => {
    setSearchOpen(true);
    showMobileSidebar(false);
  }, [showMobileSidebar]);

  const closeSearch = useCallback(() => setSearchOpen(false), []);

  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (!event.metaKey && !event.ctrlKey) return;
      if (drawerOpen) return;
      if (event.key === CHAT_SHORTCUT) {
        event.preventDefault();
        toggleChat();
        return;
      }
      if (event.key === SEARCH_SHORTCUT) {
        event.preventDefault();
        openSearch();
        return;
      }
      const target = event.target;
      const typing =
        target instanceof HTMLElement &&
        target.closest('input, textarea, select, [contenteditable="true"]');
      if (event.key === SIDEBAR_SHORTCUT && !typing) {
        event.preventDefault();
        toggleSidebar();
      }
    }

    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [toggleSidebar, toggleChat, openSearch, drawerOpen]);

  const sidebar = useMemo(
    () => ({
      collapsed,
      openMobile,
      setOpenMobile: showMobileSidebar,
      toggle: toggleSidebar,
    }),
    [collapsed, openMobile, showMobileSidebar, toggleSidebar],
  );

  const chat = useMemo(
    () => ({
      open: chatOpen,
      setOpen: showChat,
      toggle: toggleChat,
      about: chatAbout,
      setAbout: setChatAbout,
    }),
    [chatOpen, showChat, toggleChat, chatAbout],
  );

  const search = useMemo(
    () => ({ open: searchOpen, openSearch, closeSearch }),
    [searchOpen, openSearch, closeSearch],
  );

  return (
    <SidebarContext value={sidebar}>
      <ChatContext value={chat}>
        <SearchContext value={search}>{children}</SearchContext>
      </ChatContext>
    </SidebarContext>
  );
}
