'use client';
import { useState } from 'react';
import StylePresetPill from './StylePresetPill';
import { STYLE_PRESETS, PROMPT_EXAMPLES } from '@/lib/constants';
import type { StylePreset } from '@/types';

interface PromptInputProps {
  onGenerate: (prompt: string, stylePreset?: StylePreset) => void;
  isDisabled: boolean;
  isGenerating: boolean;
  clipCount: number;
}

export default function PromptInput({ onGenerate, isDisabled, isGenerating, clipCount }: PromptInputProps) {
  const [prompt, setPrompt] = useState('');
  const [selectedPreset, setSelectedPreset] = useState<StylePreset | null>(null);

  const placeholder = PROMPT_EXAMPLES[0];

  const handleSubmit = () => {
    if (!prompt.trim() && !selectedPreset) return;
    const finalPrompt = prompt.trim() || `Create a ${selectedPreset || 'cinematic'} style edit`;
    onGenerate(finalPrompt, selectedPreset || undefined);
  };

  const handlePresetClick = (id: StylePreset) => {
    setSelectedPreset(prev => prev === id ? null : id);
  };

  const canGenerate = clipCount > 0 && (prompt.trim() || selectedPreset) && !isDisabled;

  return (
    <div className="space-y-4">
      {/* Style presets */}
      <div>
        <label className="text-xs font-medium text-[var(--color-text-muted)] uppercase tracking-wider mb-2 block">
          Quick Style
        </label>
        <div className="flex gap-2 flex-wrap">
          {STYLE_PRESETS.map(preset => (
            <StylePresetPill
              key={preset.id}
              {...preset}
              isActive={selectedPreset === preset.id}
              onClick={handlePresetClick}
            />
          ))}
        </div>
      </div>

      {/* Prompt textarea */}
      <div>
        <label className="text-xs font-medium text-[var(--color-text-muted)] uppercase tracking-wider mb-2 block">
          Describe Your Edit
        </label>
        <div className="relative">
          <textarea
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder={placeholder}
            rows={3}
            className="w-full bg-[var(--color-bg-tertiary)] border border-[var(--color-border)] rounded-xl px-4 py-3 text-sm text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)] focus:outline-none focus:border-[var(--color-accent-start)] transition-colors resize-none"
            id="prompt-input"
            onKeyDown={(e) => {
              if (e.key === 'Enter' && (e.metaKey || e.ctrlKey) && canGenerate) {
                handleSubmit();
              }
            }}
          />
        </div>
      </div>

      {/* Generate button */}
      <button
        onClick={handleSubmit}
        disabled={!canGenerate}
        className="btn-primary w-full text-sm flex items-center justify-center gap-2"
        id="generate-button"
      >
        {isGenerating ? (
          <>
            <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full" style={{ animation: 'spin 1s linear infinite' }} />
            AI is working...
          </>
        ) : (
          <>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2" />
            </svg>
            Generate Edit
            <span className="text-xs opacity-70">⌘↵</span>
          </>
        )}
      </button>

      {clipCount === 0 && (
        <p className="text-xs text-center text-[var(--color-text-muted)]">
          Upload raw clips first to enable generation
        </p>
      )}
    </div>
  );
}
