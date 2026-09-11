import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, Bell, Sun, Moon, LogOut, User, Zap, Upload } from 'lucide-react';
import { useLiveStore } from '../../store/liveStore';
import { useAuthStore } from '../../store/authStore';
import AnomalyInjectorModal from '../shared/AnomalyInjectorModal';
import DataUploadModal from '../shared/DataUploadModal';

export function TopBar() {
  const isWsConnected = useLiveStore((state) => state.isWsConnected);
  const theme = useLiveStore((state) => state.theme);
  const toggleTheme = useLiveStore((state) => state.toggleTheme);
  const { username, role, logout } = useAuthStore();
  const searchQuery = useLiveStore((state) => state.searchQuery);
  const setSearchQuery = useLiveStore((state) => state.setSearchQuery);
  const navigate = useNavigate();
  const [timeStr, setTimeStr] = useState<string>('');
  const [isInjectorOpen, setIsInjectorOpen] = useState(false);
  const [isUploadOpen, setIsUploadOpen] = useState(false);

  useEffect(() => {
    function updateClock() {
      const now = new Date();
      setTimeStr(
        now.toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short", year: "numeric" }) +
          " " + now.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" }) + " IST"
      );
    }
    updateClock();
    const interval = setInterval(updateClock, 10000);
    return () => clearInterval(interval);
  }, []);

  function handleLogout() {
    logout();
    navigate("/login", { replace: true });
  }

  return (
    <header className="h-16 bg-[#faf7f2] dark:bg-[#f0ebe3] border-b border-[#cecac8] px-6 flex items-center justify-between shrink-0 font-mono text-xs">

      <div className="relative w-72">
        <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-[#797776]" />
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder="Search stations, cities..."
          className="w-full bg-[#f6f3f1] border border-[#cecac8] rounded-full pl-9 pr-4 py-1.5 text-xs text-[#4b5563] placeholder-[#797776] focus:outline-none focus:border-[#3b82f6]"
        />
      </div>

      <div className="flex items-center gap-3">
        <button
          onClick={() => setIsUploadOpen(true)}
          className="flex items-center gap-1.5 bg-[#3b82f6]/10 hover:bg-[#3b82f6]/20 border border-[#3b82f6]/40 text-[#2563eb] font-bold px-3 py-1.5 rounded-full text-[11px] uppercase tracking-wide transition-colors shadow-sm"
        >
          <Upload className="w-3.5 h-3.5" />
          <span>Upload CSV Data</span>
        </button>

        <button
          onClick={() => setIsInjectorOpen(true)}
          className="flex items-center gap-1.5 bg-[#ff9473]/30 hover:bg-[#ff9473]/50 border border-[#f87171] text-[#9f1239] font-bold px-3 py-1.5 rounded-full text-[11px] uppercase tracking-wide transition-colors shadow-sm"
        >
          <Zap className="w-3.5 h-3.5" />
          <span>Inject Anomaly</span>
        </button>

        <div className="flex items-center gap-2 bg-[#cfdaf5]/50 border border-[#a0b5eb] px-3 py-1 rounded-full text-[#4b5563] text-[11px] uppercase tracking-wide">
          <span className={"w-2 h-2 rounded-full " + (isWsConnected ? "bg-[#10b981]" : "bg-[#f59e0b] animate-ping")} />
          <span>{isWsConnected ? 'System Online' : 'Connecting Stream...'}</span>
        </div>
      </div>

      {/* Accessibility ARIA Live Notification Region for Screen Readers */}
      <div className="sr-only" aria-live="polite" aria-atomic="true">
        {isWsConnected ? 'System is online receiving live telemetry.' : 'Connecting to live telemetry stream.'}
      </div>

      <div className="flex items-center gap-4">
        <div className="text-[#4e4d4d] text-right">
          <div className="font-medium text-[#4b5563]">{timeStr || 'Mon, 7 Sep 2026 IST'}</div>
        </div>

        <button title="Alert Notifications" aria-label="Alert Notifications" className="p-2 rounded-full border border-[#cecac8] hover:bg-[#cfdaf5]/50 text-[#4b5563] transition-colors relative">
          <Bell className="w-4 h-4" />
          <span className="absolute top-0 right-0 w-2.5 h-2.5 rounded-full bg-[#f37a0a] border-2 border-[#f6f3f1]" />
        </button>

        <button onClick={toggleTheme} aria-label={`Switch to ${theme === 'dark' ? 'Light' : 'Dark'} Mode`} title={`Switch to ${theme === 'dark' ? 'Light' : 'Dark'} Mode`} className="p-2 rounded-full border border-[#cecac8] hover:bg-[#cfdaf5]/50 text-[#4b5563] transition-colors">
          {theme === 'dark' ? <Sun className="w-4 h-4 text-[#f59e0b]" /> : <Moon className="w-4 h-4 text-[#3b82f6]" />}
        </button>

        {username && (
          <div className="flex items-center gap-2 pl-2 border-l border-[#cecac8]">
            <div className="flex items-center gap-1.5 px-2 py-1 rounded-full bg-[#cfdaf5]/50 border border-[#a0b5eb] text-[11px]">
              <User className="w-3 h-3 text-[#3b82f6]" />
              <span className="font-semibold text-[#4b5563]">{username}</span>
              <span className="text-[9px] uppercase bg-[#3b82f6] text-white px-1.5 py-0.5 rounded-full font-bold">{role}</span>
            </div>
            <button onClick={handleLogout} title="Sign Out" className="p-2 rounded-full border border-[#cecac8] hover:bg-[#fee2e2] hover:border-[#fca5a5] text-[#797776] hover:text-[#991b1b] transition-colors">
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        )}
      </div>

      <AnomalyInjectorModal
        isOpen={isInjectorOpen}
        onClose={() => setIsInjectorOpen(false)}
      />

      <DataUploadModal
        isOpen={isUploadOpen}
        onClose={() => setIsUploadOpen(false)}
      />
    </header>
  );
}

export default TopBar;
