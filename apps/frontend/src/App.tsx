import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import Layout from './components/layout/Layout';
import NetworkHealth from './pages/NetworkHealth';
import LiveWeather from './pages/LiveWeather';
import AnomalyFeed from './pages/AnomalyFeed';
import EvidenceDetail from './pages/EvidenceDetail';
import HealingAudit from './pages/HealingAudit';
import SensorHealth from './pages/SensorHealth';
import EnergyDashboard from './pages/EnergyDashboard';
import BenchmarkResults from './pages/BenchmarkResults';

const queryClient = new QueryClient();

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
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
      </BrowserRouter>
    </QueryClientProvider>
  );
}
