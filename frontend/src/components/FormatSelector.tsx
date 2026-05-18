'use client';

import type { AspectRatio } from '@/types';
import { FORMAT_OPTIONS } from '@/lib/constants';

interface FormatSelectorProps {
  selected: AspectRatio;
  onSelect: (ratio: AspectRatio) => void;
}

export default function FormatSelector({ selected, onSelect }: FormatSelectorProps) {
  return (
    <div className="flex gap-2 flex-wrap">
      {FORMAT_OPTIONS.map((format) => {
        const isActive = selected === format.ratio;
        // Scale dimensions for preview (max 24px)
        const scale = 24 / Math.max(format.width, format.height);
        const w = Math.round(format.width * scale);
        const h = Math.round(format.height * scale);

        return (
          <button
            key={format.ratio}
            className={`format-option ${isActive ? 'active' : ''}`}
            onClick={() => onSelect(format.ratio)}
            id={`format-${format.ratio.replace(':', 'x')}`}
            type="button"
          >
            <div className="format-preview" style={{ width: w, height: h }} />
            <div className="text-center">
              <p className="text-xs font-medium text-[var(--color-text-primary)]">{format.label}</p>
              <p className="text-[10px] text-[var(--color-text-muted)]">{format.ratio}</p>
            </div>
          </button>
        );
      })}
    </div>
  );
}
