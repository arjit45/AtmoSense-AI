import { create } from 'zustand';
import { QCEventOut } from '../types/qcEvent';

interface LiveState {
  events: QCEventOut[];
  selectedStationId: string | null;
  selectedEvent: QCEventOut | null;
  isEvidenceDrawerOpen: boolean;
  theme: 'dark' | 'light';
  isWsConnected: boolean;
  addEvent: (event: QCEventOut) => void;
  setSelectedStationId: (id: string | null) => void;
  setSelectedEvent: (event: QCEventOut | null) => void;
  setIsEvidenceDrawerOpen: (open: boolean) => void;
  openEvidenceDrawer: (event?: QCEventOut) => void;
  setTheme: (theme: 'dark' | 'light') => void;
  toggleTheme: () => void;
  setWsConnected: (connected: boolean) => void;
  clearEvents: () => void;
  searchQuery: string;
  setSearchQuery: (q: string) => void;
}

export const useLiveStore = create<LiveState>((set) => ({
  events: [],
  selectedStationId: null,
  selectedEvent: null,
  isEvidenceDrawerOpen: false,
  theme: (localStorage.getItem('theme') as 'dark' | 'light') || 'light',
  isWsConnected: false,

  addEvent: (event) =>
    set((state) => {
      const exists = state.events.some((e) => e.id === event.id);
      if (exists) return state;
      const updated = [event, ...state.events].slice(0, 100);
      return { events: updated };
    }),

  setSelectedStationId: (id) => set({ selectedStationId: id }),
  setSelectedEvent: (event) => set({ selectedEvent: event }),
  setIsEvidenceDrawerOpen: (open) => set({ isEvidenceDrawerOpen: open }),
  openEvidenceDrawer: (event) =>
    set((state) => ({
      selectedEvent: event !== undefined ? event : state.selectedEvent,
      isEvidenceDrawerOpen: true,
    })),

  setTheme: (theme) => {
    localStorage.setItem('theme', theme);
    set({ theme });
  },

  toggleTheme: () =>
    set((state) => {
      const nextTheme = state.theme === 'dark' ? 'light' : 'dark';
      localStorage.setItem('theme', nextTheme);
      return { theme: nextTheme };
    }),

  setWsConnected: (connected) => set({ isWsConnected: connected }),
  clearEvents: () => set({ events: [] }),
  searchQuery: '',
  setSearchQuery: (q) => set({ searchQuery: q }),
}));
