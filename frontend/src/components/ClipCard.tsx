'use client';

interface ClipCardProps {
  filename: string;
  status: string;
  duration?: number;
  color: string;
  index: number;
}

export default function ClipCard({ filename, status, duration, color, index }: ClipCardProps) {
  const shortName = filename.length > 18 ? filename.slice(0, 15) + '...' : filename;

  return (
    <div
      className="flex items-center gap-3 p-3 rounded-xl glass-panel animate-fade-in"
      style={{ animationDelay: `${index * 0.1}s`, opacity: 0 }}
    >
      {/* Color indicator */}
      <div
        className="w-8 h-8 rounded-lg flex items-center justify-center text-xs font-bold text-white shrink-0"
        style={{ background: color }}
      >
        {index + 1}
      </div>

      {/* Info */}
      <div className="flex-1 min-w-0">
        <p className="text-sm font-medium text-[var(--color-text-primary)] truncate">{shortName}</p>
        <div className="flex items-center gap-2 mt-0.5">
          {duration && (
            <span className="text-xs font-mono text-[var(--color-text-muted)]">
              {duration.toFixed(1)}s
            </span>
          )}
          <span className={`text-xs font-medium ${
            status === 'analyzing' ? 'text-[var(--color-warning)]' :
            status === 'ready' ? 'text-[var(--color-success)]' :
            'text-[var(--color-text-muted)]'
          }`}>
            {status === 'analyzing' && '⏳ Analyzing...'}
            {status === 'ready' && '✓ Ready'}
            {status === 'uploaded' && '↑ Uploaded'}
          </span>
        </div>
      </div>
    </div>
  );
}
