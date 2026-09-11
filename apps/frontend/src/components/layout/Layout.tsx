import React, { useEffect } from 'react';
import Sidebar from './Sidebar';
import TopBar from './TopBar';
import EvidenceDrawer from '../evidence/EvidenceDrawer';
import { useLiveStore } from '../../store/liveStore';

export default function Layout({ children }: { children: React.ReactNode }) {
  const theme = useLiveStore((state) => state.theme);

  useEffect(() => {
    if (theme === 'dark') {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [theme]);

  return (
    <div className="flex h-screen overflow-hidden bg-[#f6f3f1] dark:bg-[#f0ebe3] text-[#4b5563] dark:text-[#3d3a36] font-mono selection:bg-[#3b82f6] selection:text-white">
      <Sidebar />
      <div className="flex-1 flex flex-col overflow-hidden">
        <TopBar />
        <main className="flex-1 overflow-y-auto p-6 space-y-6 bg-[#f6f3f1] dark:bg-[#f0ebe3]">
          {children}
        </main>
      </div>
      <EvidenceDrawer />
    </div>
  );
}
