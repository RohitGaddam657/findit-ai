import React from 'react';
import { motion } from 'framer-motion';

interface ConfidenceGaugeProps {
  score: number;
  label?: string;
  size?: number;
}

export const ConfidenceGauge: React.FC<ConfidenceGaugeProps> = ({ score, label, size = 84 }) => {
  const stroke = 7;
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const clamped = Math.max(0, Math.min(100, score));
  const offset = circumference - (clamped / 100) * circumference;

  const color =
    clamped >= 90
      ? '#38bdf8'
      : clamped >= 75
      ? '#8b5cf6'
      : clamped >= 50
      ? '#f59e0b'
      : '#64748b';

  return (
    <div className="flex flex-col items-center">
      <div className="relative flex items-center justify-center" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90">
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            stroke="rgba(148,163,184,0.18)"
            strokeWidth={stroke}
            fill="transparent"
          />
          <motion.circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            stroke={color}
            strokeWidth={stroke}
            strokeLinecap="round"
            fill="transparent"
            strokeDasharray={circumference}
            initial={{ strokeDashoffset: circumference }}
            animate={{ strokeDashoffset: offset }}
            transition={{ duration: 0.9, ease: 'easeOut' }}
            style={{ filter: `drop-shadow(0 0 8px ${color}80)` }}
          />
        </svg>
        <div className="absolute text-center">
          <div className="text-base font-bold text-white leading-none">{clamped.toFixed(1)}%</div>
        </div>
      </div>
      {label && <span className="mt-1 text-[11px] font-medium text-slate-300 text-center">{label}</span>}
    </div>
  );
};
