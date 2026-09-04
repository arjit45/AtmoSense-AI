import { create } from 'zustand';

interface FilterState {
  selectedStation: string | null;
  severityFilter: string | null;
  setSelectedStation: (stationId: string | null) => void;
  setSeverityFilter: (severity: string | null) => void;
}

export const useFilterStore = create<FilterState>((set) => ({
  selectedStation: null,
  severityFilter: null,
  setSelectedStation: (stationId) => set({ selectedStation: stationId }),
  setSeverityFilter: (severity) => set({ severityFilter: severity }),
}));
