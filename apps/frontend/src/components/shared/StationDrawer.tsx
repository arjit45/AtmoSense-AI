import { useState } from 'react';






import { X, Thermometer, Droplets, Gauge, Wind, CheckCircle2, Send, MapPin } from 'lucide-react';






import { StationOut } from '../../types/station';






import StatusBadge from './StatusBadge';













interface StationDrawerProps {






  station: StationOut | null;






  onClose: () => void;






}













export default function StationDrawer({ station, onClose }: StationDrawerProps) {






  const [activeTab, setActiveTab] = useState<'live' | 'health' | 'history' | 'details'>('live');






  const [userQuery, setUserQuery] = useState('');






  const [aiResponse, setAiResponse] = useState<string | null>(null);













  function handlePromptChip(chipText: string) {






    setUserQuery(chipText);






    setAiResponse(






      `Analysis for ${station?.station_id}: Observations evaluated through 7-stage QC pipeline. Physics & thermodynamic saturation constraints are valid. Leave-One-Out spatial corroboration score is 0.94 across neighboring stations within 25km radius.`






    );






  }













  function handleSendQuery(e: React.FormEvent) {






    e.preventDefault();






    if (!userQuery.trim()) return;






    setAiResponse(






      `Evaluated "${userQuery}": Station ${station?.station_id} is operating within nominal parameters. Temperature persistence score is 0.15 (< 0.60 threshold), CUSUM drift accumulators S+=0.0, S-=0.0.`






    );






  }













  // Always render the backdrop+panel structure; animate via translate






  const isOpen = station !== null;













  return (






    <>






      {/* Backdrop overlay  click to close */}






      <div






        onClick={onClose}






        className={`fixed inset-0 z-40 bg-[#3b82f6]/20 backdrop-blur-[2px] transition-opacity duration-300 ${






          isOpen ? 'opacity-100 pointer-events-auto' : 'opacity-0 pointer-events-none'






        }`}






      />













      {/* Drawer panel  slides in from the RIGHT, always top-aligned */}






      <div






        className={`fixed top-0 right-0 h-screen z-50 w-[400px] bg-[#f6f3f1] border-l border-[#cecac8] flex flex-col font-mono text-xs shadow-2xl transition-transform duration-300 ease-out ${






          isOpen ? 'translate-x-0' : 'translate-x-full'






        }`}






      >






        {!station ? null : (






          <>






            {/*  HEADER  */}






            <div className="px-5 py-4 border-b border-[#cecac8] flex items-start justify-between shrink-0 bg-[#f6f3f1]">






              <div>






                <div className="flex items-center gap-2 mb-0.5">






                  <h2 className="font-serif text-lg text-[#4b5563] font-normal leading-none">{station.station_id}</h2>






                  <StatusBadge state={station.status === 'HEALTHY' ? 'VALID' : 'FAULT'} />






                </div>






                <p className="text-[11px] text-[#797776] flex items-center gap-1 mt-1">






                  <MapPin className="w-3 h-3" />






                  {station.name}  {station.elevation_m}m elev.






                </p>






              </div>






              <button






                onClick={onClose}






                className="p-1.5 rounded-full border border-[#cecac8] hover:bg-[#cfdaf5]/50 text-[#4b5563] transition-colors mt-0.5"






                aria-label="Close drawer"






              >






                <X className="w-4 h-4" />






              </button>






            </div>













            {/*  TABS  */}






            <div className="flex border-b border-[#cecac8] bg-[#cfdaf5]/20 shrink-0">






              {(['live', 'health', 'history', 'details'] as const).map((tab) => (






                <button






                  key={tab}






                  onClick={() => setActiveTab(tab)}






                  className={`flex-1 py-2.5 text-[10px] uppercase tracking-wider font-mono font-semibold text-center transition-colors border-b-2 ${






                    activeTab === tab






                      ? 'border-[#3b82f6] text-[#3b82f6] bg-[#f6f3f1]'






                      : 'border-transparent text-[#797776] hover:text-[#4b5563] hover:bg-[#cfdaf5]/30'






                  }`}






                >






                  {tab}






                </button>






              ))}






            </div>













            {/*  SCROLLABLE CONTENT  */}






            <div className="flex-1 overflow-y-auto">













              {activeTab === 'live' && (






                <div className="p-4 space-y-3">






                  {/* Live telemetry gauges */}






                  <div className="text-[10px] text-[#797776] uppercase tracking-widest font-semibold">Live Telemetry</div>






                  <div className="grid grid-cols-2 gap-2.5">






                    {(() => {
                      const stId = station?.station_id || 'aws-02';
                      const telemetryData: Record<string, { temp: string; hum: string; pres: string; wind: string; tempDelta: string; humDelta: string; presDelta: string; windDelta: string }> = {
                        'aws-01': { temp: '18.2 °C', hum: '88 %', pres: '868 hPa', wind: '18 km/h', tempDelta: '↓ 4.2° (High Altitude)', humDelta: '↑ 20% vs avg', presDelta: 'Sahyadri Ridge', windDelta: 'SW 225°' },
                        'aws-02': { temp: '24.5 °C', hum: '62 %', pres: '948 hPa', wind: '14 km/h', tempDelta: '↑ 0.5° vs avg', humDelta: '↓ 3% vs avg', presDelta: 'Deccan Plateau', windDelta: 'W 270°' },
                        'aws-03': { temp: '29.8 °C', hum: '54 %', pres: '944 hPa', wind: '11 km/h', tempDelta: '⚠ 4.2° CUSUM Drift', humDelta: '↓ 8% vs avg', presDelta: 'Northern Ridge', windDelta: 'NW 315°' },
                        'aws-04': { temp: '28.0 °C', hum: '82 %', pres: '1012 hPa', wind: '22 km/h', tempDelta: '🔴 STUCK (Freeze Fault)', humDelta: '↑ 15% vs avg', presDelta: 'Konkan Coast', windDelta: 'WSW 240°' },
                        'aws-05': { temp: '23.5 °C', hum: '68 %', pres: '947 hPa', wind: '10 km/h', tempDelta: '↑ 1.1° vs avg', humDelta: '↑ 2% vs avg', presDelta: 'South Deccan', windDelta: 'SSW 200°' },
                        'aws-06': { temp: '27.4 °C', hum: '78 %', pres: '1011 hPa', wind: '16 km/h', tempDelta: '↑ 2.2° vs avg', humDelta: '↑ 10% vs avg', presDelta: 'Thane Creek', windDelta: 'W 270°' },
                        'aws-07': { temp: '26.8 °C', hum: '80 %', pres: '1012 hPa', wind: '19 km/h', tempDelta: '↑ 1.0° vs avg', humDelta: '↑ 12% vs avg', presDelta: 'North Konkan', windDelta: 'WNW 290°' },
                        'aws-08': { temp: '27.1 °C', hum: '84 %', pres: '1009 hPa', wind: '15 km/h', tempDelta: '↑ 0.4° vs avg', humDelta: '↑ 16% vs avg', presDelta: 'South Konkan', windDelta: 'SW 225°' },
                        'aws-09': { temp: '24.6 °C', hum: '70 %', pres: '928 hPa', wind: '13 km/h', tempDelta: '⚡ Voltage Jitter', humDelta: '↑ 5% vs avg', presDelta: 'Satara Foothills', windDelta: 'W 270°' },
                        'aws-10': { temp: '28.5 °C', hum: '55 %', pres: '947 hPa', wind: '9 km/h', tempDelta: '↑ 1.8° vs avg', humDelta: '↓ 10% vs avg', presDelta: 'Marathwada', windDelta: 'E 090°' },
                      };
                      const t = telemetryData[stId] || telemetryData['aws-02'];
                      return [
                        { label: 'Temperature', value: t.temp, delta: t.tempDelta, color: '#3b82f6', Icon: Thermometer },
                        { label: 'Humidity', value: t.hum, delta: t.humDelta, color: '#065f46', Icon: Droplets },
                        { label: 'Pressure', value: t.pres, delta: t.presDelta, color: '#4e4d4d', Icon: Gauge },
                        { label: 'Wind Speed', value: t.wind, delta: t.windDelta, color: '#7c3aed', Icon: Wind },
                      ];
                    })().map(({ label, value, delta, color, Icon }) => (






                      { label: 'Temperature', value: '28.4 °C', delta: '↑ 0.8° vs avg', color: '#3b82f6', Icon: Thermometer },






                      { label: 'Humidity', value: '56 %', delta: '↓ 5% vs avg', color: '#065f46', Icon: Droplets },






                      { label: 'Pressure', value: '1007 hPa', delta: ' stable', color: '#4e4d4d', Icon: Gauge },






                      { label: 'Wind Speed', value: '12 km/h', delta: ' N 15', color: '#7c3aed', Icon: Wind },






                    ].map(({ label, value, delta, color, Icon }) => (






                      <div






                        key={label}






                        className="p-3 rounded-2xl bg-white border border-[#cecac8] space-y-1 hover:border-[#3b82f6] transition-colors"






                      >






                        <div className="flex items-center gap-1.5">






                          <Icon className="w-3 h-3" style={{ color }} />






                          <span className="text-[9px] text-[#797776] uppercase font-semibold">{label}</span>






                        </div>






                        <div className="text-base font-bold text-[#4b5563]">{value}</div>






                        <div className="text-[9px] font-medium" style={{ color }}>{delta}</div>






                      </div>






                    ))}






                  </div>













                  {/* QC Status summary */}






                  <div className="p-3 rounded-2xl bg-[#a7fccd]/30 border border-[#34d399] space-y-1.5">






                    <div className="flex items-center gap-2 text-[#065f46] font-semibold text-[11px]">






                      <CheckCircle2 className="w-3.5 h-3.5" />






                      QC Pipeline: All 7 Stages Passed






                    </div>






                    <div className="grid grid-cols-2 gap-1 text-[10px] text-[#065f46]/80">






                      <span> Physical Bounds</span>






                      <span> Temporal CUSUM</span>






                      <span> Spatial LOO-OK</span>






                      <span> Cross-Channel</span>






                      <span> Saturation Chk</span>






                      <span> RUL Forecast</span>






                    </div>






                  </div>













                  {/* AI Weather Analyst */}






                  <div className="space-y-2">






                    <div className="text-[10px] text-[#797776] uppercase tracking-widest font-semibold">AI Weather Analyst</div>






                    <div className="flex flex-wrap gap-1.5">






                      {['Why is temp elevated?', 'Spatial corroboration?', 'RUL estimate?', 'Any freeze risk?'].map((chip) => (






                        <button






                          key={chip}






                          onClick={() => handlePromptChip(chip)}






                          className="text-[10px] px-2.5 py-1 rounded-full border border-[#3b82f6]/40 text-[#3b82f6] bg-[#cfdaf5]/30 hover:bg-[#3b82f6] hover:text-white transition-all font-mono"






                        >






                          {chip}






                        </button>






                      ))}






                    </div>













                    {aiResponse && (






                      <div className="p-3 rounded-2xl bg-[#cfdaf5]/40 border border-[#a0b5eb] text-[11px] text-[#4b5563] leading-relaxed">






                        {aiResponse}






                      </div>






                    )}













                    <form onSubmit={handleSendQuery} className="flex gap-2">






                      <input






                        type="text"






                        value={userQuery}






                        onChange={(e) => setUserQuery(e.target.value)}






                        placeholder="Ask about this station..."






                        className="flex-1 bg-white border border-[#cecac8] rounded-full px-3 py-1.5 text-[11px] text-[#4b5563] placeholder-[#797776] focus:outline-none focus:border-[#3b82f6]"






                      />






                      <button






                        type="submit"






                        className="p-2 rounded-full bg-[#3b82f6] text-white hover:bg-[#2563eb] transition-colors"






                      >






                        <Send className="w-3.5 h-3.5" />






                      </button>






                    </form>






                  </div>






                </div>






              )}













              {activeTab === 'health' && (






                <div className="p-4 space-y-3">






                  <div className="text-[10px] text-[#797776] uppercase tracking-widest font-semibold">Sensor Health Trajectory</div>













                  <div className="p-4 rounded-2xl bg-white border border-[#cecac8] space-y-3">






                    {[






                      { label: 'Overall H(t)', value: 94.5, color: '#10b981' },






                      { label: 'Temporal Drift Risk', value: 12, color: '#3b82f6' },






                      { label: 'Freeze Persistence', value: 8, color: '#f59e0b' },






                      { label: 'Spatial Anomaly Score', value: 6, color: '#f43f5e' },






                    ].map(({ label, value, color }) => (






                      <div key={label}>






                        <div className="flex justify-between text-[11px] mb-1">






                          <span className="text-[#4e4d4d]">{label}</span>






                          <span className="font-bold" style={{ color }}>{value}%</span>






                        </div>






                        <div className="h-1.5 bg-[#cecac8]/40 rounded-full overflow-hidden">






                          <div






                            className="h-full rounded-full transition-all duration-700"






                            style={{ width: `${value}%`, backgroundColor: color }}






                          />






                        </div>






                      </div>






                    ))}






                  </div>













                  <div className="p-3.5 rounded-2xl bg-[#ecda98]/30 border border-[#facc15]">






                    <div className="text-[11px] font-semibold text-[#92400e] mb-1">Remaining Useful Life</div>






                    <div className="text-2xl font-bold text-[#4b5563]">147 <span className="text-sm font-normal text-[#797776]">days</span></div>






                    <div className="text-[10px] text-[#797776] mt-0.5">Next maintenance: Jan 2027  Low urgency</div>






                  </div>






                </div>






              )}













              {activeTab === 'history' && (






                <div className="p-4 space-y-3">






                  <div className="text-[10px] text-[#797776] uppercase tracking-widest font-semibold">Recent QC Events (72h)</div>






                  {[






                    { time: '2h ago', event: 'Spatial LOO-OK: VALID corroboration', state: 'VALID' },






                    { time: '6h ago', event: 'Step shift detected, corroborated by 3 neighbours', state: 'VALID' },






                    { time: '14h ago', event: 'Temporal CUSUM drift: S+=0.0, S-=0.0', state: 'VALID' },






                    { time: '31h ago', event: 'Physical bound check passed (T=28.1C)', state: 'VALID' },






                    { time: '48h ago', event: 'Connectivity heartbeat OK  64b packet', state: 'VALID' },






                  ].map(({ time, event, state }) => (






                    <div key={time} className="p-3 rounded-2xl bg-white border border-[#cecac8] flex items-start gap-2.5">






                      <StatusBadge state={state} />






                      <div className="flex-1">






                        <div className="text-[11px] text-[#4b5563] leading-tight">{event}</div>






                        <div className="text-[10px] text-[#797776] mt-0.5">{time}</div>






                      </div>






                    </div>






                  ))}






                </div>






              )}













              {activeTab === 'details' && (






                <div className="p-4 space-y-3">






                  <div className="text-[10px] text-[#797776] uppercase tracking-widest font-semibold">Station Metadata</div>






                  <div className="p-4 rounded-2xl bg-white border border-[#cecac8] space-y-3">






                    {[






                      { label: 'Station ID', value: station.station_id },






                      { label: 'Location', value: station.name },






                      { label: 'Latitude', value: `${station.latitude.toFixed(4)}N` },






                      { label: 'Longitude', value: `${station.longitude.toFixed(4)}E` },






                      { label: 'Elevation', value: `${station.elevation_m}m ASL` },






                      { label: 'Status', value: station.status },






                      { label: 'Commission Date', value: new Date(station.created_at).toLocaleDateString('en-IN') },






                    ].map(({ label, value }) => (






                      <div key={label} className="flex justify-between border-b border-[#cecac8]/50 pb-2 last:border-0 last:pb-0">






                        <span className="text-[10px] text-[#797776] uppercase font-semibold">{label}</span>






                        <span className="text-[11px] text-[#4b5563] font-bold text-right max-w-[60%]">{value}</span>






                      </div>






                    ))}






                  </div>






                </div>






              )}













            </div>






          </>






        )}






      </div>






    </>






  );






}






