'use client';
import type { StylePreset } from '@/types';

interface StylePresetPillProps {
  id: StylePreset;
  label: string;
  icon: string;
  isActive: boolean;
  onClick: (id: StylePreset) => void;
}

export default function StylePresetPill({ id, label, icon, isActive, onClick }: StylePresetPillProps) {
  return (
    <button
      className={`preset-pill ${isActive ? 'active' : ''}`}
      onClick={() => onClick(id)}
      type="button"
    >
      <span className="mr-1.5">{icon}</span>
      {label}
    </button>
  );
}
