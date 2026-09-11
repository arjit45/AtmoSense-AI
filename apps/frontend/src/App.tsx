import React, { Component, ErrorInfo, ReactNode } from 'react';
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

interface Props {
  children?: ReactNode;
}

interface State {
  hasError: boolean;
  error: Error | null;
}

class ErrorBoundary extends Component<Props, State> {
  public state: State = {
    hasError: false,
    error: null,
  };

  public static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  public componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error('Uncaught React error:', error, errorInfo);
  }

  public render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen bg-[#f6f3f1] font-mono flex items-center justify-center p-6 text-xs text-[#4b5563]">
          <div className="max-w-md w-full bg-white border border-[#cecac8] rounded-3xl p-6 shadow-sm space-y-4 text-center">
            <div className="w-12 h-12 bg-[#fee2e2] text-[#991b1b] rounded-full flex items-center justify-center mx-auto text-xl font-bold flex items-center justify-center">
              !
            </div>
            <h2 className="font-serif text-xl font-normal text-[#4b5563]">Dashboard Component Notice</h2>
            <p className="text-[#797776]">
              A temporary render exception occurred. Retrying dashboard view...
            </p>
            <div className="bg-[#f6f3f1] p-3 rounded-2xl border border-[#cecac8] font-mono text-[10px] text-left overflow-x-auto text-[#9f1239]">
              {this.state.error?.message || 'Unknown render exception'}
            </div>
            <button
              onClick={() => {
                this.setState({ hasError: false, error: null });
                window.location.reload();
              }}
              className="w-full bg-[#3b82f6] text-white py-2.5 rounded-full font-bold uppercase tracking-wider hover:bg-[#2563eb] transition-colors"
            >
              Reload Dashboard Panel
            </button>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}

const queryClient = new QueryClient();

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

export default function App() {
  return (
    <ErrorBoundary>
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route
              path="/*"
              element={
                <ProtectedRoute>
                  <Layout>
                    <ErrorBoundary>
                      <Routes>
                        <Route path="/" element={<Navigate to="/network" replace />} />
                        <Route path="/network" element={<NetworkHealth />} />
                        <Route path="/weather" element={<Navigate to="/network" replace />} />
                        <Route path="/anomalies" element={<AnomalyFeed />} />
                        <Route path="/evidence" element={<Navigate to="/anomalies" replace />} />
                        <Route path="/healing" element={<HealingAudit />} />
                        <Route path="/health" element={<SensorHealth />} />
                        <Route path="/energy" element={<EnergyDashboard />} />
                        <Route path="/benchmarks" element={<BenchmarkResults />} />
                      </Routes>
                    </ErrorBoundary>
                  </Layout>
                </ProtectedRoute>
              }
            />
          </Routes>
        </BrowserRouter>
      </QueryClientProvider>
    </ErrorBoundary>
  );
}
