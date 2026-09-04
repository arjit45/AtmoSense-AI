import type { Config } from 'tailwindcss';

export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        atmos: {
          dark: '#0f172a',
          card: '#1e293b',
          accent: '#38bdf8',
          valid: '#22c55e',
          suspect: '#eab308',
          fault: '#ef4444',
          healing: '#f97316',
        },
      },
    },
  },
  plugins: [],
} satisfies Config;
