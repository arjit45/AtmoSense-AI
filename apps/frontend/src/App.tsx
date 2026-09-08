import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useAuthStore } from './store/authStore';
import Layout from './components/layout/Layout';
import Login from './pages/Login';
import NetworkHealth from './pages/NetworkHealth';
import LiveWeather from './pages/LiveWeather';
import AnomalyFeed from './pages/AnomalyFeed';
import EvidenceDetail from './pages/EvidenceDetail';
import HealingAudit from './pages/HealingAudit';
import SensorHealth from './pages/SensorHealth';
import EnergyDashboard from './pages/EnergyDashboard';
import BenchmarkResults from './pages/BenchmarkResults';

const queryClient = new QueryClient();

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route
            path="/*"
            element={
              <ProtectedRoute>
                <Layout>
                  <Routes>
                    <Route path="/" element={<Navigate to="/network" replace />} />
                    <Route path="/network" element={<NetworkHealth />} />
                    <Route path="/weather" element={<LiveWeather />} />
                    <Route path="/anomalies" element={<AnomalyFeed />} />
                    <Route path="/evidence" element={<EvidenceDetail />} />
                    <Route path="/healing" element={<HealingAudit />} />
                    <Route path="/health" element={<SensorHealth />} />
                    <Route path="/energy" element={<EnergyDashboard />} />
                    <Route path="/benchmarks" element={<BenchmarkResults />} />
                  </Routes>
                </Layout>
              </ProtectedRoute>
            }
          />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
