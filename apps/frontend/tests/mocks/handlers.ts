import { http, HttpResponse } from 'msw';

export const handlers = [
  http.get('/api/v1/data/', () => {
    return HttpResponse.json([
      {
        id: 1,
        station_id: 'AWS-101',
        timestamp: new Date().toISOString(),
        temperature_c: 24.5,
        pressure_hpa: 1013.25,
        humidity_rh: 55.0,
      },
    ]);
  }),
  http.get('/api/v1/anomalies/', () => {
    return HttpResponse.json([]);
  }),
  http.get('/api/v1/stations/', () => {
    return HttpResponse.json([
      {
        station_id: 'AWS-101',
        name: 'Central Station',
        latitude: 28.61,
        longitude: 77.20,
        elevation_m: 216.0,
        status: 'ACTIVE',
        created_at: new Date().toISOString(),
      },
    ]);
  }),
];
