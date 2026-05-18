'use client';

import { useEffect, useState } from 'react';
import type { ConnectorInfo, TargetSoftware } from '@/types';
import { api } from '@/lib/api';

interface SoftwareSelectorProps {
  value: TargetSoftware;
  onChange: (software: TargetSoftware) => void;
}

const SOFTWARE_META: Record<string, { icon: string; shortDesc: string }> = {
  ffmpeg:   { icon: '🎬', shortDesc: 'Server render — always available' },
  fcpxml:   { icon: '🍎', shortDesc: 'Import into Final Cut Pro' },
  premiere: { icon: '🎞️', shortDesc: 'Requires CEP panel + Premiere Pro' },
  davinci:  { icon: '🎨', shortDesc: 'Requires DaVinci Resolve Studio' },
};

export default function SoftwareSelector({ value, onChange }: SoftwareSelectorProps) {
  const [connectors, setConnectors] = useState<ConnectorInfo[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getConnectors()
      .then(data => setConnectors(data.connectors))
      .catch(() => {
        // Fallback static list if API unavailable
        setConnectors([
          { name: 'ffmpeg', display_name: 'FFmpeg (Standalone)', available: true,
            availability: 'available', requires_app: false,
            message: 'Ready', version: null, output_formats: ['mp4'] },
          { name: 'fcpxml', display_name: 'Final Cut Pro (FCPXML)', available: true,
            availability: 'available', requires_app: false,
            message: 'Ready', version: null, output_formats: ['fcpxml'] },
          { name: 'premiere', display_name: 'Adobe Premiere Pro', available: false,
            availability: 'unavailable', requires_app: true,
            message: 'Open Premiere + enable panel', version: null, output_formats: ['mp4'] },
          { name: 'davinci', display_name: 'DaVinci Resolve', available: false,
            availability: 'unavailable', requires_app: true,
            message: 'Requires Resolve Studio', version: null, output_formats: ['mp4'] },
        ]);
      })
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px' }}>
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none"
          stroke="var(--color-primary)" strokeWidth="2" strokeLinecap="round">
          <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5"/>
        </svg>
        <span style={{ fontSize: '11px', fontWeight: 600, letterSpacing: '0.08em',
          color: 'var(--color-text-muted)', textTransform: 'uppercase' }}>
          Target Software
        </span>
      </div>

      {loading ? (
        <div style={{ display: 'flex', gap: '8px' }}>
          {[1,2,3,4].map(i => (
            <div key={i} style={{ height: '72px', flex: 1, borderRadius: '10px',
              background: 'var(--color-bg-tertiary)', animation: 'pulse 1.5s infinite' }} />
          ))}
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' }}>
          {connectors.map(connector => {
            const meta = SOFTWARE_META[connector.name] || { icon: '🔌', shortDesc: '' };
            const isSelected = value === connector.name;
            const isAvailable = connector.available;

            return (
              <button
                key={connector.name}
                id={`software-${connector.name}`}
                onClick={() => isAvailable && onChange(connector.name as TargetSoftware)}
                disabled={!isAvailable}
                title={connector.message}
                style={{
                  padding: '10px 12px',
                  borderRadius: '10px',
                  border: `1.5px solid ${isSelected
                    ? 'var(--color-primary)'
                    : isAvailable
                      ? 'var(--color-border)'
                      : 'var(--color-border)'}`,
                  background: isSelected
                    ? 'rgba(124, 58, 237, 0.12)'
                    : 'var(--color-bg-tertiary)',
                  cursor: isAvailable ? 'pointer' : 'not-allowed',
                  opacity: isAvailable ? 1 : 0.45,
                  textAlign: 'left',
                  transition: 'all 0.15s ease',
                  position: 'relative',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '4px',
                }}
              >
                {/* Available dot */}
                <span style={{
                  position: 'absolute', top: '8px', right: '8px',
                  width: '6px', height: '6px', borderRadius: '50%',
                  background: isAvailable ? '#4ade80' : '#6b7280',
                  boxShadow: isAvailable ? '0 0 6px #4ade80' : 'none',
                }} />

                <span style={{ fontSize: '18px', lineHeight: 1 }}>{meta.icon}</span>
                <span style={{
                  fontSize: '11px', fontWeight: 600,
                  color: isSelected ? 'var(--color-primary)' : 'var(--color-text)',
                  lineHeight: 1.2,
                }}>
                  {connector.display_name.split(' (')[0]}
                </span>
                <span style={{ fontSize: '10px', color: 'var(--color-text-muted)', lineHeight: 1.3 }}>
                  {meta.shortDesc}
                </span>
              </button>
            );
          })}
        </div>
      )}

      {/* Output format indicator */}
      {!loading && (
        <div style={{ marginTop: '8px', fontSize: '11px', color: 'var(--color-text-muted)',
          display: 'flex', alignItems: 'center', gap: '6px' }}>
          <span>Output:</span>
          {connectors.find(c => c.name === value)?.output_formats.map(fmt => (
            <span key={fmt} style={{
              padding: '2px 6px', borderRadius: '4px', fontSize: '10px', fontWeight: 600,
              background: 'var(--color-bg-secondary)',
              color: 'var(--color-primary)',
              border: '1px solid var(--color-border)',
              textTransform: 'uppercase', letterSpacing: '0.05em',
            }}>
              .{fmt}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
