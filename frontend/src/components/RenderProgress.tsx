'use client';

interface RenderProgressProps {
  progress: number;
  message: string;
  status: string;
}

export default function RenderProgress({ progress, message, status }: RenderProgressProps) {
  const steps = [
    { id: 'planning', label: 'AI Planning', icon: '🧠' },
    { id: 'rendering', label: 'Rendering', icon: '🎬' },
    { id: 'complete', label: 'Complete', icon: '✅' },
  ];

  const currentStepIndex = steps.findIndex(s => s.id === status);

  return (
    <div className="glass-panel-static p-5 space-y-5 animate-fade-in">
      <div className="flex items-center gap-2">
        <div className="w-5 h-5 border-2 border-[var(--color-accent-start)] border-t-transparent rounded-full" style={{ animation: status !== 'complete' ? 'spin 1s linear infinite' : 'none' }} />
        <h3 className="text-sm font-semibold text-[var(--color-text-primary)]">
          {status === 'complete' ? 'Render Complete!' : 'Processing...'}
        </h3>
      </div>

      {/* Step indicators */}
      <div className="flex items-center gap-2">
        {steps.map((step, i) => (
          <div key={step.id} className="flex items-center gap-2 flex-1">
            <div className={`w-8 h-8 rounded-lg flex items-center justify-center text-sm shrink-0 transition-all ${
              i <= currentStepIndex 
                ? 'gradient-accent' 
                : 'bg-[var(--color-bg-elevated)]'
            }`}>
              {step.icon}
            </div>
            <span className={`text-xs font-medium ${
              i <= currentStepIndex 
                ? 'text-[var(--color-text-primary)]' 
                : 'text-[var(--color-text-muted)]'
            }`}>
              {step.label}
            </span>
            {i < steps.length - 1 && (
              <div className={`flex-1 h-px ${
                i < currentStepIndex 
                  ? 'bg-[var(--color-accent-start)]' 
                  : 'bg-[var(--color-border)]'
              }`} />
            )}
          </div>
        ))}
      </div>

      {/* Progress bar */}
      <div>
        <div className="flex justify-between mb-2">
          <span className="text-xs text-[var(--color-text-secondary)]">{message}</span>
          <span className="text-xs font-mono text-[var(--color-text-muted)]">
            {Math.round(progress * 100)}%
          </span>
        </div>
        <div className="progress-bar">
          <div 
            className="progress-bar-fill" 
            style={{ width: `${progress * 100}%` }}
          />
        </div>
      </div>
    </div>
  );
}
