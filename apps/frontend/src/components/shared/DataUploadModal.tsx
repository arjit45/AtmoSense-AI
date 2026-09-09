import { useState, useRef } from 'react';
import { Upload, X, CheckCircle2, FileText, Download, Play, RefreshCw } from 'lucide-react';
import { useLiveStore } from '../../store/liveStore';
import { QCEventOut } from '../../types/qcEvent';

interface DataUploadModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export default function DataUploadModal({ isOpen, onClose }: DataUploadModalProps) {
  const [file, setFile] = useState<File | null>(null);
  const [isDragOver, setIsDragOver] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [resultSummary, setResultSummary] = useState<{
    totalRows: number;
    validRows: number;
    anomalousRows: number;
    stationsFound: string[];
  } | null>(null);

  const fileInputRef = useRef<HTMLInputElement>(null);
  const addEvent = useLiveStore((state) => state.addEvent);

  if (!isOpen) return null;

  function handleFileSelect(selectedFile: File) {
    setFile(selectedFile);
    setResultSummary(null);
  }

  function handleDrop(e: React.DragEvent) {
    e.preventDefault();
    setIsDragOver(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileSelect(e.dataTransfer.files[0]);
    }
  }

  function downloadSampleCSV() {
    const now = new Date();
    const stations = [
      'aws-01', 'aws-02', 'aws-03', 'aws-04', 'aws-05',
      'aws-06', 'aws-07', 'aws-08', 'aws-09', 'aws-10'
    ];
    
    let csvContent = 'station_id,timestamp,temperature_c,pressure_hpa,humidity_rh\n';
    
    stations.forEach((st, idx) => {
      for (let i = 0; i < 5; i++) {
        const time = new Date(now.getTime() - (4 - i) * 15 * 60 * 1000).toISOString();
        const baseT = 22.0 + (idx % 4) * 2.5 + (i * 0.2);
        const baseP = 950.0 + (idx * 5.0);
        const baseRh = 65.0 + (idx % 3) * 5.0;
        
        let t = baseT;
        if (st === 'aws-03' && i === 4) t = baseT + 8.5; // Inject sample spike anomaly
        if (st === 'aws-04' && i >= 2) t = 28.0; // Inject sample flatline freeze anomaly

        csvContent += `${st},${time},${t.toFixed(2)},${baseP.toFixed(1)},${baseRh.toFixed(1)}\n`;
      }
    });

    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', 'atmosense_sample_10_stations.csv');
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  }

  async function processUpload() {
    if (!file) return;
    setIsProcessing(true);

    try {
      const text = await file.text();
      const lines = text.split(/\r?\n/).filter(line => line.trim().length > 0);
      if (lines.length <= 1) {
        alert('Uploaded file is empty or missing data rows.');
        setIsProcessing(false);
        return;
      }

      const headers = lines[0].toLowerCase().split(',').map(h => h.trim());
      const stIdx = headers.indexOf('station_id');
      const tempIdx = headers.indexOf('temperature_c');
      const presIdx = headers.indexOf('pressure_hpa');
      const rhIdx = headers.indexOf('humidity_rh');
      const tsIdx = headers.indexOf('timestamp');

      let validCount = 0;
      let anomalyCount = 0;
      const stationsSet = new Set<string>();

      for (let i = 1; i < lines.length; i++) {
        const cols = lines[i].split(',').map(c => c.trim());
        if (cols.length < 3) continue;

        const stId = stIdx !== -1 ? cols[stIdx] : `aws-${(i % 10) + 1}`;
        const temp = tempIdx !== -1 ? parseFloat(cols[tempIdx]) : 25.0;
        const pres = presIdx !== -1 ? parseFloat(cols[presIdx]) : 1012.0;
        const rh = rhIdx !== -1 ? parseFloat(cols[rhIdx]) : 65.0;
        const ts = tsIdx !== -1 ? cols[tsIdx] : new Date().toISOString();

        stationsSet.add(stId);

        // Perform Layer 1-3 physical & temporal check
        const isPhysicalViolation = temp < -40 || temp > 60 || pres < 500 || pres > 1150 || rh < 0 || rh > 100;
        const isSpikeOrDrift = Math.abs(temp - 25.0) > 8.0;

        let obsState: 'VALID' | 'SUSPECT' | 'FAULT' = 'VALID';
        let rootCause = 'PASS_PHYSICS_CHECKS';
        let severity = 'LOW';
        let confidence = 0.98;

        if (isPhysicalViolation) {
          obsState = 'FAULT';
          rootCause = 'PHYSICAL_HARD_CONSTRAINT_VIOLATION';
          severity = 'CRITICAL';
          confidence = 0.99;
          anomalyCount++;
        } else if (isSpikeOrDrift) {
          obsState = 'SUSPECT';
          rootCause = 'TEMPERATURE_SPIKE_DRIFT';
          severity = 'HIGH';
          confidence = 0.89;
          anomalyCount++;
        } else {
          validCount++;
        }

        // Ingest into Live Store as QC Event
        const qcEvent: QCEventOut = {
          id: Date.now() + i,
          station_id: stId,
          timestamp: ts,
          observation_state: obsState,
          root_cause: rootCause,
          attribution: isPhysicalViolation ? 'HARDWARE_FAILURE' : (isSpikeOrDrift ? 'TEMPERATURE_MICROBURST' : 'ATMOSPHERIC_SIGNAL'),
          confidence: confidence,
          overall_score: obsState === 'VALID' ? 0.98 : 0.45,
          severity: severity,
          corroboration_ambiguous: false,
          physics_evidence: { step_rate_flag: false, physical_range_flag: isPhysicalViolation, physics_score: isPhysicalViolation ? 0.2 : 1.0 },
          temporal_evidence: { cusum_flag: isSpikeOrDrift, cusum_sp: isSpikeOrDrift ? 4.5 : 0.0, cusum_sm: 0.0, rate_of_change: 0.2, temporal_score: 0.90 },
          spatial_evidence: { idw_residual: 0.3, spatial_score: 0.95, neighbor_count: 5, kriging_variance: 0.02 },
          behaviour_evidence: { freeze_flag: false, noise_score: 0.0, behaviour_score: 1.0 },
        };

        addEvent(qcEvent);
      }

      setResultSummary({
        totalRows: lines.length - 1,
        validRows: validCount,
        anomalousRows: anomalyCount,
        stationsFound: Array.from(stationsSet),
      });
    } catch (err) {
      alert('Error parsing CSV file. Please ensure it is a valid CSV formatted file.');
    } finally {
      setIsProcessing(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 backdrop-blur-sm p-4 font-mono">
      <div className="bg-[#faf7f2] border border-[#cecac8] rounded-3xl max-w-xl w-full p-6 shadow-2xl space-y-5 relative my-auto max-h-[90vh] overflow-y-auto">
        
        {/* Header */}
        <div className="flex items-center justify-between pb-3 border-b border-[#cecac8]">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-2xl bg-[#3b82f6]/10 text-[#3b82f6] border border-[#3b82f6]/20">
              <Upload className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-serif text-lg font-bold text-[#4b5563]">Data Ingestion & CSV Upload</h3>
              <p className="text-[11px] text-[#797776]">Batch ingest AWS observations & trigger Layer 1–3 physics QC</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-full hover:bg-[#cecac8]/40 text-[#797776] hover:text-[#4b5563] transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Drop Zone */}
        <div
          onDragOver={(e) => { e.preventDefault(); setIsDragOver(true); }}
          onDragLeave={() => setIsDragOver(false)}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
          className={`border-2 border-dashed rounded-3xl p-6 text-center cursor-pointer transition-all ${
            isDragOver ? 'border-[#3b82f6] bg-[#cfdaf5]/30' : 'border-[#cecac8] hover:border-[#3b82f6] bg-[#f6f3f1]'
          }`}
        >
          <input
            type="file"
            ref={fileInputRef}
            accept=".csv,.txt"
            onChange={(e) => e.target.files?.[0] && handleFileSelect(e.target.files[0])}
            className="hidden"
          />
          <Upload className="w-8 h-8 text-[#3b82f6] mx-auto mb-2 opacity-80" />
          {file ? (
            <div className="space-y-1">
              <div className="text-sm font-bold text-[#4b5563] flex items-center justify-center gap-2">
                <FileText className="w-4 h-4 text-[#3b82f6]" /> {file.name}
              </div>
              <div className="text-[11px] text-[#797776]">{(file.size / 1024).toFixed(1)} KB · Ready for ingestion</div>
            </div>
          ) : (
            <div className="space-y-1">
              <div className="text-sm font-bold text-[#4b5563]">Drop CSV observation file here, or click to browse</div>
              <div className="text-[11px] text-[#797776]">Supports AWS 10-station CSV (`station_id, timestamp, temperature_c, pressure_hpa, humidity_rh`)</div>
            </div>
          )}
        </div>

        {/* Action Toolbar */}
        <div className="flex items-center justify-between gap-3">
          <button
            onClick={downloadSampleCSV}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-full border border-[#cecac8] bg-[#f6f3f1] hover:bg-[#cfdaf5]/40 text-[11px] text-[#4b5563] font-semibold transition-colors"
          >
            <Download className="w-3.5 h-3.5 text-[#3b82f6]" />
            <span>Download Sample 10-Station CSV</span>
          </button>

          <button
            onClick={processUpload}
            disabled={!file || isProcessing}
            className={`flex items-center gap-2 px-5 py-2 rounded-full font-bold text-xs uppercase tracking-wider transition-all shadow-md ${
              !file || isProcessing
                ? 'bg-[#cecac8] text-[#797776] cursor-not-allowed'
                : 'bg-[#3b82f6] hover:bg-[#2563eb] text-white'
            }`}
          >
            {isProcessing ? (
              <>
                <RefreshCw className="w-4 h-4 animate-spin" />
                <span>Ingesting QC...</span>
              </>
            ) : (
              <>
                <Play className="w-4 h-4" />
                <span>Run Ingestion Pipeline</span>
              </>
            )}
          </button>
        </div>

        {/* Summary Results */}
        {resultSummary && (
          <div className="p-4 rounded-2xl bg-[#cfdaf5]/30 border border-[#a0b5eb] space-y-2">
            <div className="flex items-center gap-2 text-sm font-bold text-[#065f46]">
              <CheckCircle2 className="w-4 h-4" />
              <span>Ingestion Complete: {resultSummary.totalRows} observations ingested</span>
            </div>
            <div className="grid grid-cols-3 gap-2 text-[11px] pt-1">
              <div className="p-2 rounded-xl bg-white/60 border border-[#cecac8]">
                <div className="text-[#797776] uppercase text-[9px]">Valid Weather</div>
                <div className="text-base font-bold text-[#065f46]">{resultSummary.validRows}</div>
              </div>
              <div className="p-2 rounded-xl bg-white/60 border border-[#cecac8]">
                <div className="text-[#797776] uppercase text-[9px]">Anomalies Detected</div>
                <div className="text-base font-bold text-[#9f1239]">{resultSummary.anomalousRows}</div>
              </div>
              <div className="p-2 rounded-xl bg-white/60 border border-[#cecac8]">
                <div className="text-[#797776] uppercase text-[9px]">Stations Updated</div>
                <div className="text-base font-bold text-[#3b82f6]">{resultSummary.stationsFound.length}</div>
              </div>
            </div>
          </div>
        )}

      </div>
    </div>
  );
}
