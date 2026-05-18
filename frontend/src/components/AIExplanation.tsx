'use client';
import { useState, useEffect } from 'react';

interface AIExplanationProps {
  explanation: string;
  editPlan: {
    total_duration: number;
    cuts: { in: number; out: number }[];
    bpm: number | null;
    color_grade: string;
    captions: unknown[];
    beat_sync_points: number[];
  } | null;
}

export default function AIExplanation({ explanation, editPlan }: AIExplanationProps) {
  const [displayedText, setDisplayedText] = useState('');
  const [isTyping, setIsTyping] = useState(true);

  useEffect(() => {
    if (!explanation) return;
    setTimeout(() => {
      setDisplayedText('');
      setIsTyping(true);
    }, 0);

    let i = 0;
    const interval = setInterval(() => {
      if (i < explanation.length) {
        setDisplayedText(explanation.slice(0, i + 1));
        i++;
      } else {
        setIsTyping(false);
        clearInterval(interval);
      }
    }, 15);

    return () => clearInterval(interval);
  }, [explanation]);

  if (!explanation && !editPlan) return null;

  const avgCutDuration = editPlan?.cuts.length
    ? (editPlan.cuts.reduce((s, c) => s + (c.out - c.in), 0) / editPlan.cuts.length).toFixed(1)
    : '0';

  return (
    <div className="glass-panel-static p-5 space-y-4 animate-fade-in">
      <div className="flex items-center gap-2">
        <div className="w-6 h-6 rounded-lg gradient-accent flex items-center justify-center">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2">
            <path d="M12 2a10 10 0 1 0 10 10H12V2z" />
            <path d="M12 2a10 10 0 0 1 10 10" />
          </svg>
        </div>
        <h3 className="text-sm font-semibold text-[var(--color-text-primary)]">AI Edit Summary</h3>
      </div>

      {/* Stats row */}
      {editPlan && (
        <div className="grid grid-cols-4 gap-2">
          <div className="stat-card text-center">
            <div className="stat-value text-[var(--color-accent)]">{editPlan.cuts.length}</div>
            <div className="stat-label">Cuts</div>
          </div>
          <div className="stat-card text-center">
            <div className="stat-value text-[var(--color-accent)]">{avgCutDuration}s</div>
            <div className="stat-label">Avg Cut</div>
          </div>
          <div className="stat-card text-center">
            <div className="stat-value text-[var(--color-accent)]">{editPlan.bpm || '—'}</div>
            <div className="stat-label">BPM</div>
          </div>
          <div className="stat-card text-center">
            <div className="stat-value text-[var(--color-accent)] text-base">{editPlan.color_grade.replace(/_/g, ' ')}</div>
            <div className="stat-label">Grade</div>
          </div>
        </div>
      )}

      {/* AI explanation text */}
      {explanation && (
        <div className="text-sm text-[var(--color-text-secondary)] leading-relaxed">
          {displayedText}
          {isTyping && <span className="inline-block w-1.5 h-4 bg-[var(--color-accent)] ml-0.5" style={{ animation: 'blink 0.8s infinite' }} />}
        </div>
      )}
    </div>
  );
}
