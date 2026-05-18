'use client';
import { useState } from 'react';
import Header from '@/components/Header';
import UploadZone from '@/components/UploadZone';
import ReferenceUpload from '@/components/ReferenceUpload';
import ClipCard from '@/components/ClipCard';
import PromptInput from '@/components/PromptInput';
import FormatSelector from '@/components/FormatSelector';
import SoftwareSelector from '@/components/SoftwareSelector';
import VideoPreview from '@/components/VideoPreview';
import TimelineVisual from '@/components/TimelineVisual';
import AIExplanation from '@/components/AIExplanation';
import RenderProgress from '@/components/RenderProgress';
import { useUpload } from '@/hooks/useUpload';
import { useProject } from '@/hooks/useProject';
import { CLIP_COLORS } from '@/lib/constants';
import type { AspectRatio, StylePreset } from '@/types';

export default function Home() {
  const { uploadClips, uploadReference, isUploading, uploadProgress } = useUpload();
  const { state, addClips, setReference, generate } = useProject();
  const [aspectRatio, setAspectRatio] = useState<AspectRatio>('16:9');
  const [targetSoftware, setTargetSoftware] = useState<import('@/types').TargetSoftware>('ffmpeg');

  const handleClipsSelected = async (files: File[]) => {
    const result = await uploadClips(files, state.projectId || undefined);
    if (result) {
      addClips(result.clips, result.projectId);
    }
  };

  const handleReferenceSelected = async (file: File) => {
    const result = await uploadReference(file, state.projectId || undefined);
    if (result) {
      setReference(result.reference, result.projectId);
    }
  };

  const handleGenerate = (prompt: string, stylePreset?: StylePreset) => {
    generate(prompt, aspectRatio, stylePreset, targetSoftware);
  };

  const isProcessing = ['planning', 'rendering'].includes(state.status);
  const isComplete = state.status === 'complete';

  return (
    <div className="min-h-screen bg-[var(--color-bg-primary)]">
      <Header />

      <main className="pt-20 pb-8 px-4 md:px-6 max-w-[1600px] mx-auto">
        {/* Hero section — shown when idle */}
        {state.status === 'idle' && state.clips.length === 0 && (
          <div className="text-center py-12 animate-fade-in">
            <h2 className="text-4xl md:text-5xl font-bold tracking-tight mb-4">
              <span className="gradient-text">AI-Powered</span> Video Editing
            </h2>
            <p className="text-lg text-[var(--color-text-secondary)] max-w-2xl mx-auto mb-2">
              Upload your clips, describe your vision, and let AI create a professional edit automatically.
            </p>
            <p className="text-sm text-[var(--color-text-muted)]">
              Zero editing knowledge required. The AI makes every decision.
            </p>
          </div>
        )}

        {/* Main workspace grid */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 mt-6">

          {/* ─── Left Panel: Upload & Clips ─── */}
          <div className="lg:col-span-3 space-y-5 animate-slide-in-left">
            {/* Raw clips upload */}
            <div>
              <h3 className="text-xs font-semibold text-[var(--color-text-muted)] uppercase tracking-wider mb-3 flex items-center gap-2">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <rect x="2" y="2" width="20" height="20" rx="2.18" ry="2.18" />
                  <line x1="7" y1="2" x2="7" y2="22" />
                  <line x1="17" y1="2" x2="17" y2="22" />
                  <line x1="2" y1="12" x2="22" y2="12" />
                </svg>
                Raw Clips
              </h3>
              <UploadZone
                onFilesSelected={handleClipsSelected}
                isUploading={isUploading}
                progress={uploadProgress}
                clipCount={state.clips.length}
              />
              {/* Clip list */}
              {state.clips.length > 0 && (
                <div className="mt-3 space-y-2">
                  {state.clips.map((clip, i) => (
                    <ClipCard
                      key={clip.id}
                      filename={clip.filename}
                      status={clip.status}
                      duration={clip.duration}
                      color={CLIP_COLORS[i % CLIP_COLORS.length]}
                      index={i}
                    />
                  ))}
                </div>
              )}
            </div>

            {/* Reference video upload */}
            <div>
              <h3 className="text-xs font-semibold text-[var(--color-text-muted)] uppercase tracking-wider mb-3 flex items-center gap-2">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z" />
                  <path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z" />
                </svg>
                Reference Style
              </h3>
              <ReferenceUpload
                onFileSelected={handleReferenceSelected}
                isUploading={isUploading}
                progress={uploadProgress}
                reference={state.reference}
              />
            </div>

            {/* Format selector */}
            <div>
              <h3 className="text-xs font-semibold text-[var(--color-text-muted)] uppercase tracking-wider mb-3 flex items-center gap-2">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <rect x="3" y="3" width="18" height="18" rx="2" />
                  <line x1="3" y1="9" x2="21" y2="9" />
                </svg>
                Output Format
              </h3>
              <FormatSelector selected={aspectRatio} onSelect={setAspectRatio} />
            </div>

            {/* Software selector */}
            <div className="mt-5">
              <SoftwareSelector value={targetSoftware} onChange={setTargetSoftware} />
            </div>
          </div>

          {/* ─── Center Panel: Prompt + Preview ─── */}
          <div className="lg:col-span-6 space-y-5 animate-fade-in">
            {/* Prompt input */}
            <div className="glass-panel-static p-5">
              <PromptInput
                onGenerate={handleGenerate}
                isDisabled={isProcessing}
                isGenerating={isProcessing}
                clipCount={state.clips.length}
              />
            </div>

            {/* Render progress */}
            {isProcessing && (
              <RenderProgress
                progress={state.progress}
                message={state.progressMessage}
                status={state.status}
              />
            )}

            {/* Error message */}
            {state.status === 'error' && (
              <div className="glass-panel-static p-4 border-[var(--color-error)]/30 animate-fade-in">
                <div className="flex items-center gap-2 text-[var(--color-error)]">
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <circle cx="12" cy="12" r="10" />
                    <line x1="15" y1="9" x2="9" y2="15" />
                    <line x1="9" y1="9" x2="15" y2="15" />
                  </svg>
                  <span className="text-sm font-medium">Error</span>
                </div>
                <p className="text-sm text-[var(--color-text-secondary)] mt-2">{state.error}</p>
              </div>
            )}

            {/* Video preview */}
            <VideoPreview jobId={state.jobId} outputUrl={state.outputUrl} />

            {/* AI explanation */}
            {(state.aiExplanation || state.editPlan) && (
              <AIExplanation
                explanation={state.aiExplanation}
                editPlan={state.editPlan}
              />
            )}
          </div>

          {/* ─── Right Panel: Timeline + Export ─── */}
          <div className="lg:col-span-3 space-y-5 animate-slide-in-right">
            {/* Timeline */}
            <div>
              <h3 className="text-xs font-semibold text-[var(--color-text-muted)] uppercase tracking-wider mb-3 flex items-center gap-2">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <line x1="2" y1="12" x2="22" y2="12" />
                  <polyline points="8 5 2 12 8 19" />
                  <polyline points="16 5 22 12 16 19" />
                </svg>
                Timeline
              </h3>
              <TimelineVisual editPlan={state.editPlan} />
            </div>

            {/* Edit plan details */}
            {state.editPlan && (
              <div className="space-y-3 animate-fade-in">
                <h3 className="text-xs font-semibold text-[var(--color-text-muted)] uppercase tracking-wider flex items-center gap-2">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" />
                    <polyline points="14 2 14 8 20 8" />
                  </svg>
                  Edit Details
                </h3>
                <div className="glass-panel-static p-4 space-y-3">
                  <div className="flex justify-between text-sm">
                    <span className="text-[var(--color-text-muted)]">Style</span>
                    <span className="text-[var(--color-text-primary)] text-right text-xs max-w-[60%]">{state.editPlan.style_summary}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-[var(--color-text-muted)]">Duration</span>
                    <span className="font-mono text-[var(--color-text-primary)]">{state.editPlan.total_duration.toFixed(1)}s</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-[var(--color-text-muted)]">Aspect Ratio</span>
                    <span className="font-mono text-[var(--color-text-primary)]">{state.editPlan.aspect_ratio}</span>
                  </div>
                  {state.editPlan.captions.length > 0 && (
                    <div className="flex justify-between text-sm">
                      <span className="text-[var(--color-text-muted)]">Captions</span>
                      <span className="font-mono text-[var(--color-text-primary)]">{state.editPlan.captions.length}</span>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Export controls */}
            {isComplete && state.jobId && (
              <div className="space-y-3 animate-slide-in-up">
                <h3 className="text-xs font-semibold text-[var(--color-text-muted)] uppercase tracking-wider">Export</h3>
                <a
                  href={`http://localhost:8000/api/export/${state.jobId}/download`}
                  className="btn-primary w-full text-sm flex items-center justify-center gap-2 no-underline"
                  download
                >
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4" />
                    <polyline points="7 10 12 15 17 10" />
                    <line x1="12" y1="15" x2="12" y2="3" />
                  </svg>
                  Download Video
                </a>
                <button
                  onClick={() => window.location.reload()}
                  className="btn-secondary w-full text-sm"
                  type="button"
                >
                  ↻ New Project
                </button>
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
