'use client';
import { useCallback, useRef, useState } from 'react';
import { ACCEPTED_VIDEO_TYPES, ACCEPTED_VIDEO_EXTENSIONS } from '@/lib/constants';

interface ReferenceUploadProps {
  onFileSelected: (file: File) => void;
  isUploading: boolean;
  progress: number;
  reference: { filename: string; status: string } | null;
}

export default function ReferenceUpload({ onFileSelected, isUploading, progress, reference }: ReferenceUploadProps) {
  const [isDragging, setIsDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback(() => setIsDragging(false), []);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    const file = Array.from(e.dataTransfer.files).find(f =>
      ACCEPTED_VIDEO_TYPES.includes(f.type)
    );
    if (file) onFileSelected(file);
  }, [onFileSelected]);

  const handleClick = () => inputRef.current?.click();

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) onFileSelected(file);
  };

  return (
    <div
      className={`upload-zone ${isDragging ? 'dragging' : ''}`}
      style={{ borderColor: reference ? 'var(--color-accent-start)' : undefined }}
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
      onClick={handleClick}
      id="upload-zone-reference"
    >
      <input
        ref={inputRef}
        type="file"
        accept={ACCEPTED_VIDEO_EXTENSIONS}
        onChange={handleChange}
        className="hidden"
      />

      <div className="relative z-10">
        {isUploading ? (
          <div className="space-y-3">
            <div className="w-10 h-10 mx-auto border-2 border-[var(--color-accent-end)] border-t-transparent rounded-full" style={{ animation: 'spin 1s linear infinite' }} />
            <p className="text-sm text-[var(--color-text-secondary)]">Analyzing style...</p>
            <div className="progress-bar max-w-[200px] mx-auto">
              <div className="progress-bar-fill" style={{ width: `${progress}%` }} />
            </div>
          </div>
        ) : reference ? (
          <div className="space-y-2">
            <div className="w-10 h-10 mx-auto rounded-xl gradient-accent flex items-center justify-center">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2">
                <polyline points="20 6 9 17 4 12" />
              </svg>
            </div>
            <p className="text-sm font-medium text-[var(--color-text-accent)]">{reference.filename}</p>
            <p className="text-xs text-[var(--color-text-muted)]">
              {reference.status === 'analyzing' ? '⏳ Extracting style...' : '✓ Style profile ready'}
            </p>
          </div>
        ) : (
          <>
            <div className="w-12 h-12 mx-auto mb-3 rounded-xl bg-[rgba(139,92,246,0.15)] flex items-center justify-center">
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#8b5cf6" strokeWidth="2">
                <rect x="2" y="3" width="20" height="14" rx="2" />
                <path d="M8 21h8" />
                <path d="M12 17v4" />
                <polygon points="10 8 16 11 10 14 10 8" fill="#8b5cf6" stroke="none" />
              </svg>
            </div>
            <p className="text-sm font-medium text-[var(--color-text-primary)]">Drop a reference video</p>
            <p className="text-xs text-[var(--color-text-muted)] mt-1">
              AI will replicate its editing style
            </p>
          </>
        )}
      </div>
    </div>
  );
}
