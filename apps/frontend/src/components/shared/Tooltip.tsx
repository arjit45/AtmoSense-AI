import React from 'react';

export default function Tooltip({ text, children }: { text: string; children: React.ReactNode }) {
  return (
    <div className="relative group inline-block">
      {children}
      <div className="absolute bottom-full mb-1 hidden group-hover:block bg-slate-900 text-slate-200 text-xs p-2 rounded shadow-lg z-10 whitespace-nowrap">
        {text}
      </div>
    </div>
  );
}
