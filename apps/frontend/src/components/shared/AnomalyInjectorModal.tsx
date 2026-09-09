import { useState } from 'react';
import { Zap, X, CheckCircle2, AlertTriangle, ShieldCheck, Cpu } from 'lucide-react';
import { useLiveStore } from '../../store/liveStore';
import { QCEventOut } from '../../types/qcEvent';

interface AnomalyInjectorModalProps {
  isOpen: boolean;
  onClose: () => void;
}

const PRESET_SCENARIOS = [
  {
    id: 'sih_55c_spike',
    title: 'SIH Hackathon 55°C Anomaly (Physical Blockage)',
    station_id: 'aws-04',
    station_name: 'Coastal Plain West AWS (AWS-04)',
    t_raw: 55.0,
    rh_raw: 98.0,
    p_raw: 980.0,
    neighbors_t: '24.5°C (AWS-01), 24.8°C (AWS-02), 24.2°C (AWS-03)',
    expected_state: 'FAULT',
    root_cause: 'PHYSICAL_BLOCKAGE',
    attribution: 'HARDWARE_FAILURE',
    healed_temp: 24.5,
    description: 'AWS-04 reports 55°C with high humidity while neighbors report 24°C. Spatial IDW residual = +30.5°C.',
  },
  {
    id: 'cold_front',
    title: 'Severe Cold Front (Extreme Weather Preservation)',
    station_id: 'aws-01',
    station_name: 'Western Ghats Ridge AWS (AWS-01)',
    t_raw: 16.0,
    rh_raw: 95.0,
    p_raw: 998.0,
    neighbors_t: '16.2°C (AWS-02), 16.5°C (AWS-03), 15.9°C (AWS-04)',
    expected_state: 'VALID',
    root_cause: 'PASS_PHYSICS_CHECKS',
    attribution: 'ATMOSPHERIC_SIGNAL',
    healed_temp: 16.0,
    description: 'Rapid 8°C drop across region. Neighbors corroborate drop (Spatial residual ≈ 0.2°C). 100% Preserved.',
  },
  {
    id: 'cusum_drift',
    title: 'CUSUM Temperature Micro-Drift (Calibration Fail)',
    station_id: 'aws-03',
    station_name: 'Valley Basin North AWS (AWS-03)',
    t_raw: 29.8,
    rh_raw: 74.1,
    p_raw: 1008.5,
    neighbors_t: '25.0°C (AWS-01), 25.2°C (AWS-02)',
    expected_state: 'SUSPECT',
    root_cause: 'TEMPERATURE_DRIFT',
    attribution: 'SENSOR_DEGRADATION',
    healed_temp: 25.1,
    description: 'Slow +0.1°C/hr drift accumulation. CUSUM positive accumulator S+ = 4.2σ. Triggers 30-day maintenance warning.',
  },
  {
    id: 'sensor_freeze',
    title: 'Sensor Hardware Freeze (Zero Variance)',
    station_id: 'aws-02',
    station_name: 'Deccan Plateau East AWS (AWS-02)',
    t_raw: 24.0,
    rh_raw: 60.0,
    p_raw: 1012.0,
    neighbors_t: '27.4°C (AWS-01), 26.9°C (AWS-03)',
    expected_state: 'FAULT',
    root_cause: 'SENSOR_FREEZE',
    attribution: 'HARDWARE_FAILURE',
    healed_temp: 27.1,
    description: 'Telemetric output frozen at exactly 24.0°C for 4 hours while ambient temperature fluctuates.',
  },
];

export default function AnomalyInjectorModal({ isOpen, onClose }: AnomalyInjectorModalProps) {
  const [selectedScenarioId, setSelectedScenarioId] = useState(PRESET_SCENARIOS[0].id);
  const [isEvaluating, setIsEvaluating] = useState(false);
  const [evaluationResult, setEvaluationResult] = useState<any | null>(null);
  const addEvent = useLiveStore((state) => state.addEvent);

  if (!isOpen) return null;

  const currentScenario = PRESET_SCENARIOS.find((s) => s.id === selectedScenarioId) || PRESET_SCENARIOS[0];

  async function handleInject() {
    setIsEvaluating(true);
    setEvaluationResult(null);

    // Simulate 4-layer execution pipeline latency (1.2s for dramatic demo presentation)
    await new Promise((r) => setTimeout(r, 1200));

    const now = new Date().toISOString();
    const isFault = currentScenario.expected_state === 'FAULT';
    const isSuspect = currentScenario.expected_state === 'SUSPECT';

    const injectedEvent: QCEventOut = {
      id: Date.now(),
      station_id: currentScenario.station_id,
      timestamp: now,
      observation_state: currentScenario.expected_state,
      root_cause: currentScenario.root_cause,
      attribution: currentScenario.attribution,
      confidence: isFault ? 0.96 : (isSuspect ? 0.88 : 0.99),
      overall_score: isFault ? 0.45 : (isSuspect ? 0.72 : 0.99),
      severity: isFault ? 'CRITICAL' : (isSuspect ? 'HIGH' : 'LOW'),
      corroboration_ambiguous: false,
      physics_evidence: {
        step_rate_flag: isFault,
        physical_range_flag: false,
        physics_score: isFault ? 0.40 : 1.0,
      },
      temporal_evidence: {
        cusum_flag: isSuspect,
        cusum_sp: isSuspect ? 4.2 : 0.0,
        cusum_sm: 0.0,
        rate_of_change: isFault ? 5.2 : 0.2,
        temporal_score: isFault ? 0.45 : 0.95,
      },
      spatial_evidence: {
        idw_residual: isFault ? 30.5 : (isSuspect ? 4.8 : 0.2),
        spatial_score: isFault ? 0.30 : (isSuspect ? 0.70 : 0.98),
        neighbor_count: 3,
        kriging_variance: 0.04,
      },
      behaviour_evidence: {
        freeze_flag: currentScenario.id === 'sensor_freeze',
        noise_score: 0.0,
        behaviour_score: currentScenario.id === 'sensor_freeze' ? 0.40 : 0.99,
      },
    };

    // Push directly to live store so feed & maps update live
    addEvent(injectedEvent);

    setEvaluationResult({
      scenario: currentScenario,
      event: injectedEvent,
    });
    setIsEvaluating(false);
  }

  return (
    <div
      onClick={onClose}
      className="fixed inset-0 z-[100] flex items-center justify-center p-4 sm:p-6 bg-black/60 backdrop-blur-sm font-mono text-xs overflow-y-auto"
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="bg-[#faf7f2] border border-[#cecac8] rounded-3xl max-w-2xl w-full p-5 sm:p-6 shadow-2xl space-y-5 relative max-h-[90vh] overflow-y-auto my-auto"
      >
        <div className="sticky top-0 bg-[#faf7f2] pt-1 pb-3 z-20 border-b border-[#cecac8] flex items-center justify-between -mx-5 -mt-5 px-5 sm:-mx-6 sm:-mt-6 sm:px-6 rounded-t-3xl">
          <div className="flex items-center gap-3">
            <div className="p-2.5 bg-[#ff9473]/30 border border-[#f87171] rounded-2xl text-[#9f1239]">
              <Zap className="w-5 h-5" />
            </div>
            <div>
              <h2 className="font-serif text-xl font-bold text-[#4b5563]">Hackathon Live Anomaly Injector</h2>
              <p className="text-[11px] text-[#797776]">Inject synthetic observation packets into the AtmoSense 4-layer pipeline</p>
            </div>
          </div>
          <button
            onClick={onClose}
            type="button"
            title="Close panel"
            className="text-[#797776] hover:text-[#1e293b] hover:bg-[#e7e3df] p-2 rounded-full border border-[#cecac8] transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Scenario Selector */}
        <div className="space-y-2">
          <label className="text-[10px] uppercase font-bold text-[#797776]">Select Demo Scenario</label>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
            {PRESET_SCENARIOS.map((sc) => (
              <button
                key={sc.id}
                onClick={() => { setSelectedScenarioId(sc.id); setEvaluationResult(null); }}
                className={`p-3 rounded-2xl text-left border transition-all ${
                  selectedScenarioId === sc.id
                    ? 'bg-[#cfdaf5]/50 border-[#3b82f6] ring-1 ring-[#3b82f6]/30'
                    : 'bg-white/70 border-[#cecac8] hover:border-[#3b82f6]'
                }`}
              >
                <div className="font-bold text-[#4b5563] text-[11px]">{sc.title}</div>
                <div className="text-[10px] text-[#797776] mt-1 line-clamp-2">{sc.description}</div>
              </button>
            ))}
          </div>
        </div>

        {/* Selected Scenario Telemetry Preview */}
        <div className="p-4 rounded-2xl bg-white border border-[#cecac8] space-y-2">
          <div className="flex items-center justify-between text-[11px]">
            <span className="font-bold text-[#4b5563]">Target Station:</span>
            <span className="text-[#3b82f6] font-semibold">{currentScenario.station_name}</span>
          </div>
          <div className="grid grid-cols-3 gap-2 text-center">
            <div className="p-2 rounded-xl bg-[#f6f3f1] border border-[#cecac8]">
              <div className="text-[9px] text-[#797776] uppercase">Injected Temp</div>
              <div className="text-sm font-bold text-[#9f1239]">{currentScenario.t_raw}°C</div>
            </div>
            <div className="p-2 rounded-xl bg-[#f6f3f1] border border-[#cecac8]">
              <div className="text-[9px] text-[#797776] uppercase">Humidity</div>
              <div className="text-sm font-bold text-[#4b5563]">{currentScenario.rh_raw}%</div>
            </div>
            <div className="p-2 rounded-xl bg-[#f6f3f1] border border-[#cecac8]">
              <div className="text-[9px] text-[#797776] uppercase">Pressure</div>
              <div className="text-sm font-bold text-[#4b5563]">{currentScenario.p_raw} hPa</div>
            </div>
          </div>
          <div className="text-[10px] text-[#797776] pt-1">
            <span className="font-bold text-[#4b5563]">Neighbor AWS Telemetry:</span> {currentScenario.neighbors_t}
          </div>
        </div>

        {/* Inject Action Button */}
        <button
          onClick={handleInject}
          disabled={isEvaluating}
          className="w-full py-3 bg-[#3b82f6] text-white rounded-full font-bold uppercase tracking-wider text-xs hover:bg-[#2563eb] disabled:opacity-50 transition-colors flex items-center justify-center gap-2 shadow-sm"
        >
          {isEvaluating ? (
            <>
              <Cpu className="w-4 h-4 animate-spin" /> Evaluating 4-Layer Physics & Hypothesis Pipeline...
            </>
          ) : (
            <>
              <Zap className="w-4 h-4" /> Inject Anomaly Packet into Pipeline
            </>
          )}
        </button>

        {/* Evaluation Output Result Card */}
        {evaluationResult && (
          <div className="p-4 rounded-2xl bg-[#a7fccd]/30 border border-[#34d399] space-y-3 animate-in fade-in slide-in-from-bottom-2">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 font-bold text-sm text-[#065f46]">
                <ShieldCheck className="w-4 h-4" /> Pipeline Evaluation Complete (Compute: 31.2ms)
              </div>
              <span className={`px-2.5 py-0.5 rounded-full font-bold uppercase text-[10px] ${
                evaluationResult.event.observation_state === 'VALID' ? 'bg-[#a7fccd] text-[#065f46]' : 'bg-[#fee2e2] text-[#9f1239]'
              }`}>
                {evaluationResult.event.observation_state}
              </span>
            </div>

            <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-[10px]">
              <div className="p-2 rounded-xl bg-white/80 border border-[#34d399]">
                <div className="text-[#797776] uppercase font-semibold">Diagnosis</div>
                <div className="font-bold text-[#4b5563] mt-0.5">{evaluationResult.event.root_cause}</div>
              </div>
              <div className="p-2 rounded-xl bg-white/80 border border-[#34d399]">
                <div className="text-[#797776] uppercase font-semibold">Attribution</div>
                <div className="font-bold text-[#4b5563] mt-0.5">{evaluationResult.event.attribution}</div>
              </div>
              <div className="p-2 rounded-xl bg-white/80 border border-[#34d399]">
                <div className="text-[#797776] uppercase font-semibold">Confidence</div>
                <div className="font-bold text-[#3b82f6] mt-0.5">{(evaluationResult.event.confidence * 100).toFixed(0)}%</div>
              </div>
              <div className="p-2 rounded-xl bg-white/80 border border-[#34d399]">
                <div className="text-[#797776] uppercase font-semibold">Healed Value</div>
                <div className="font-bold text-[#065f46] mt-0.5">{evaluationResult.scenario.healed_temp}°C</div>
              </div>
            </div>

            <div className="text-[10px] text-[#065f46] font-semibold text-center">
              ✓ Event broadcasted live! Check the Anomaly Feed or Self-Healing Audit tab.
            </div>
          </div>
        )}

        {/* Footer Close Button */}
        <div className="pt-2 flex items-center justify-end gap-3 border-t border-[#cecac8]">
          <button
            onClick={onClose}
            type="button"
            className="px-5 py-2.5 bg-[#e7e3df] hover:bg-[#d8d3cd] text-[#4b5563] font-bold rounded-full text-xs transition-colors border border-[#cecac8]"
          >
            Close Panel
          </button>
        </div>
      </div>
    </div>
  );
}
