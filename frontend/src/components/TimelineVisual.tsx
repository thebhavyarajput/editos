'use client';
import { CLIP_COLORS } from '@/lib/constants';
import type { EditPlan } from '@/types';

interface TimelineVisualProps {
  editPlan: EditPlan | null;
}

export default function TimelineVisual({ editPlan }: TimelineVisualProps) {
  if (!editPlan || !editPlan.cuts.length) {
    return (
      <div className="timeline-track flex items-center justify-center">
        <p className="text-xs text-[var(--color-text-muted)]">Timeline will appear after generation</p>
      </div>
    );
  }

  const totalDuration = editPlan.total_duration || 
    editPlan.cuts.reduce((sum, c) => sum + (c.out - c.in), 0);

  // Build clip-to-color map
  const clipNames = [...new Set(editPlan.cuts.map(c => c.clip))];
  const colorMap: Record<string, string> = {};
  clipNames.forEach((name, i) => {
    colorMap[name] = CLIP_COLORS[i % CLIP_COLORS.length];
  });

  // Calculate positions
  const { segments } = editPlan.cuts.reduce((acc, cut, index) => {
    const duration = cut.out - cut.in;
    const left = (acc.currentTime / totalDuration) * 100;
    const width = (duration / totalDuration) * 100;
    acc.segments.push({ ...cut, left, width, index, color: colorMap[cut.clip] });
    acc.currentTime += duration;
    return acc;
  }, { segments: [] as Array<typeof editPlan.cuts[0] & { left: number; width: number; index: number; color: string }>, currentTime: 0 });

  return (
    <div className="space-y-2 animate-fade-in">
      {/* Timeline bar */}
      <div className="timeline-track relative">
        {segments.map((seg) => (
          <div
            key={seg.index}
            className="timeline-clip"
            style={{
              left: `${seg.left}%`,
              width: `${Math.max(seg.width, 1)}%`,
              background: `${seg.color}cc`,
            }}
            title={`${seg.clip} (${seg.in.toFixed(1)}s → ${seg.out.toFixed(1)}s)\nTransition: ${seg.transition}\nEffect: ${seg.effect || 'none'}`}
          >
            <span className="text-white/80 text-[10px] truncate">{seg.clip.replace(/\.\w+$/, '')}</span>
          </div>
        ))}

        {/* Beat sync markers */}
        {editPlan.beat_sync_points.map((beat, i) => (
          <div
            key={`beat-${i}`}
            className="timeline-beat-marker"
            style={{ left: `${(beat / totalDuration) * 100}%` }}
          />
        ))}

        {/* Caption markers */}
        {editPlan.captions.map((cap, i) => (
          <div
            key={`cap-${i}`}
            className="absolute bottom-0 h-[6px] bg-white/20 rounded-t"
            style={{
              left: `${(cap.start / totalDuration) * 100}%`,
              width: `${((cap.end - cap.start) / totalDuration) * 100}%`,
            }}
            title={`Caption: "${cap.text}"`}
          />
        ))}
      </div>

      {/* Time markers */}
      <div className="flex justify-between text-[10px] font-mono text-[var(--color-text-muted)] px-1">
        <span>0:00</span>
        <span>{Math.floor(totalDuration / 2 / 60)}:{Math.floor((totalDuration / 2) % 60).toString().padStart(2, '0')}</span>
        <span>{Math.floor(totalDuration / 60)}:{Math.floor(totalDuration % 60).toString().padStart(2, '0')}</span>
      </div>

      {/* Legend */}
      <div className="flex gap-3 flex-wrap">
        {clipNames.map((name) => (
          <div key={name} className="flex items-center gap-1.5">
            <div className="w-2.5 h-2.5 rounded-sm" style={{ background: colorMap[name] }} />
            <span className="text-[10px] text-[var(--color-text-muted)]">{name.replace(/\.\w+$/, '')}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
