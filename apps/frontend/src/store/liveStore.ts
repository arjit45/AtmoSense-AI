import { create } from 'zustand';
import { QCEventOut } from '../types/qcEvent';

interface LiveState {
  events: QCEventOut[];
  addEvent: (event: QCEventOut) => void;
  clearEvents: () => void;
}

export const useLiveStore = create<LiveState>((set) => ({
  events: [],
  addEvent: (event) => set((state) => ({ events: [event, ...state.events].slice(0, 100) })),
  clearEvents: () => set({ events: [] }),
}));
