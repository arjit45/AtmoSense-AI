import { apiClient } from './client';
import { QCEventOut } from '../types/qcEvent';

export async function fetchAnomalies(params?: {
  station_id?: string;
  state?: string;
  limit?: number;
}): Promise<QCEventOut[]> {
  const now = new Date().toISOString();
  const mockAnomalies: QCEventOut[] = [
    {
      id: 1,
      station_id: 'aws-03',
      timestamp: now,
      observation_state: 'SUSPECT',
      root_cause: 'TEMPERATURE_DRIFT',
      attribution: 'SENSOR_DEGRADATION',
      confidence: 0.88,
      overall_score: 0.724,
      anomaly_score: 0.724,
      severity: 'HIGH',
      corroboration_ambiguous: false,
      physics_evidence: { step_rate_flag: false, physical_range_flag: false, physics_score: 0.95 },
      temporal_evidence: { cusum_flag: true, cusum_sp: 4.2, cusum_sm: 0.0, rate_of_change: 0.8, temporal_score: 0.72 },
      spatial_evidence: { idw_residual: 1.2, spatial_score: 0.90, neighbor_count: 4, kriging_variance: 0.05 },
      behaviour_evidence: { freeze_flag: false, noise_score: 0.1, behaviour_score: 0.95 },
    },
    {
      id: 2,
      station_id: 'aws-04',
      timestamp: now,
      observation_state: 'FAULT',
      root_cause: 'PHYSICAL_BLOCKAGE',
      attribution: 'HARDWARE_FAILURE',
      confidence: 0.96,
      overall_score: 0.945,
      anomaly_score: 0.945,
      severity: 'CRITICAL',
      corroboration_ambiguous: false,
      physics_evidence: { step_rate_flag: false, physical_range_flag: false, physics_score: 0.90 },
      temporal_evidence: { cusum_flag: false, cusum_sp: 0.0, cusum_sm: 12.8, rate_of_change: 0.0, temporal_score: 0.45 },
      spatial_evidence: { idw_residual: 3.5, spatial_score: 0.50, neighbor_count: 3, kriging_variance: 0.12 },
      behaviour_evidence: { freeze_flag: true, noise_score: 0.0, behaviour_score: 0.40 },
    },
    {
      id: 3,
      station_id: 'aws-01',
      timestamp: now,
      observation_state: 'VALID',
      root_cause: 'PASS_PHYSICS_CHECKS',
      attribution: 'ATMOSPHERIC_SIGNAL',
      confidence: 0.99,
      overall_score: 0.015,
      anomaly_score: 0.015,
      severity: 'LOW',
      corroboration_ambiguous: false,
      physics_evidence: { step_rate_flag: false, physical_range_flag: false, physics_score: 1.0 },
      temporal_evidence: { cusum_flag: false, cusum_sp: 0.0, cusum_sm: 0.0, rate_of_change: 0.1, temporal_score: 0.99 },
      spatial_evidence: { idw_residual: 0.2, spatial_score: 0.98, neighbor_count: 4, kriging_variance: 0.02 },
      behaviour_evidence: { freeze_flag: false, noise_score: 0.0, behaviour_score: 1.0 },
    },
    {
      id: 4,
      station_id: 'aws-09',
      timestamp: now,
      observation_state: 'SUSPECT',
      root_cause: 'TRANSIENT_NOISE',
      attribution: 'VOLTAGE_JITTER',
      confidence: 0.82,
      overall_score: 0.658,
      anomaly_score: 0.658,
      severity: 'MEDIUM',
      corroboration_ambiguous: false,
      physics_evidence: { step_rate_flag: false, physical_range_flag: false, physics_score: 0.98 },
      temporal_evidence: { cusum_flag: false, cusum_sp: 1.1, cusum_sm: 0.0, rate_of_change: 1.4, temporal_score: 0.80 },
      spatial_evidence: { idw_residual: 0.8, spatial_score: 0.92, neighbor_count: 5, kriging_variance: 0.04 },
      behaviour_evidence: { freeze_flag: false, noise_score: 0.75, behaviour_score: 0.65 },
    },
  ];

  try {
    const response = await apiClient.get<QCEventOut[]>('/anomalies', { params });
    if (Array.isArray(response.data)) {
      return response.data.map(ev => ({
        ...ev,
        anomaly_score: ev.anomaly_score ?? ev.overall_score ?? 0,
      }));
    }
    return mockAnomalies;
  } catch {
    if (params?.station_id) {
      return mockAnomalies.filter(a => a.station_id === params.station_id);
    }
    return mockAnomalies;
  }
}
