'use client';
import { useCallback, useRef, useState } from 'react';
import { ACCEPTED_VIDEO_TYPES, ACCEPTED_VIDEO_EXTENSIONS } from '@/lib/constants';

interface UploadZoneProps {
  onFilesSelected: (files: File[]) => void;
  isUploading: boolean;
  progress: number;
  clipCount: number;
}

export default function UploadZone({ onFilesSelected, isUploading, progress, clipCount }: UploadZoneProps) {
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
    const files = Array.from(e.dataTransfer.files).filter(f =>
      ACCEPTED_VIDEO_TYPES.includes(f.type)
    );
    if (files.length) onFilesSelected(files);
  }, [onFilesSelected]);

  const handleClick = () => inputRef.current?.click();

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || []);
    if (files.length) onFilesSelected(files);
  };

  return (
    <div
      className={`upload-zone ${isDragging ? 'dragging' : ''}`}
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
      onClick={handleClick}
      id="upload-zone-clips"
    >
      <input
        ref={inputRef}
        type="file"
        accept={ACCEPTED_VIDEO_EXTENSIONS}
        multiple
        onChange={handleChange}
        className="hidden"
      />

      <div className="relative z-10">
        {isUploading ? (
          <div className="space-y-3">
            <div className="w-10 h-10 mx-auto border-2 border-[var(--color-accent-start)] border-t-transparent rounded-full" style={{ animation: 'spin 1s linear infinite' }} />
            <p className="text-sm text-[var(--color-text-secondary)]">Uploading...</p>
            <div className="progress-bar max-w-[200px] mx-auto">
              <div className="progress-bar-fill" style={{ width: `${progress}%` }} />
            </div>
          </div>
        ) : (
          <>
            <div className="w-12 h-12 mx-auto mb-3 rounded-xl bg-[var(--color-accent-muted)] flex items-center justify-center">
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="var(--color-accent-start)" strokeWidth="2">
                <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4" />
                <polyline points="17 8 12 3 7 8" />
                <line x1="12" y1="3" x2="12" y2="15" />
              </svg>
            </div>
            <p className="text-sm font-medium text-[var(--color-text-primary)]">
              {clipCount > 0 ? 'Add more clips' : 'Drop your raw clips here'}
            </p>
            <p className="text-xs text-[var(--color-text-muted)] mt-1">
              MP4, MOV, AVI, WebM • Multiple files supported
            </p>
          </>
        )}
      </div>
    </div>
  );
}
