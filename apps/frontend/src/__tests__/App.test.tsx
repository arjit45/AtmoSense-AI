// @vitest-environment jsdom
import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import App from '../App';

// Mock the Recharts ResponsiveContainer to prevent size calculation errors in test env
vi.mock('recharts', async () => {
  const actual = await vi.importActual('recharts');
  return {
    ...actual,
    ResponsiveContainer: ({ children }: any) => (
      <div style={{ width: '100%', height: 300 }}>{children}</div>
    ),
  };
});

// Mock Leaflet as it requires a real DOM with bounding client rects
vi.mock('react-leaflet', () => ({
  MapContainer: ({ children }: any) => <div data-testid="mock-map">{children}</div>,
  TileLayer: () => <div />,
  Marker: () => <div />,
  Popup: () => <div />,
  ZoomControl: () => <div />,
  useMap: () => ({ flyTo: vi.fn(), getZoom: vi.fn() })
}));

describe('App', () => {
  it('renders without crashing', () => {
    render(<App />);
    // AtmoSense title should be present on the page (Login or Sidebar)
    expect(screen.getAllByText(/AtmoSense/i).length).toBeGreaterThan(0);
  });
});

