import { create } from 'zustand';

interface FilterState {
  stationId: string | null;
  stateFilter: string | null;
  severityFilter: string | null;
  setStationId: (id: string | null) => void;
  setStateFilter: (state: string | null) => void;
  setSeverityFilter: (severity: string | null) => void;
  resetFilters: () => void;
}

export const useFilterStore = create<FilterState>((set) => ({
  stationId: null,
  stateFilter: null,
  severityFilter: null,
  setStationId: (id) => set({ stationId: id }),
  setStateFilter: (stateFilter) => set({ stateFilter }),
  setSeverityFilter: (severityFilter) => set({ severityFilter }),
  resetFilters: () => set({ stationId: null, stateFilter: null, severityFilter: null }),
}));
