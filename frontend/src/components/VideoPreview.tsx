'use client';
import { useRef, useState } from 'react';
import { API_BASE_URL } from '@/lib/constants';

interface VideoPreviewProps {
  jobId: string | null;
  outputUrl: string | null;
}

export default function VideoPreview({ jobId, outputUrl }: VideoPreviewProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);

  if (!outputUrl || !jobId) {
    return (
      <div className="video-container aspect-video flex items-center justify-center">
        <div className="text-center space-y-3">
          <div className="w-16 h-16 mx-auto rounded-2xl bg-[var(--color-bg-elevated)] flex items-center justify-center">
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="var(--color-text-muted)" strokeWidth="1.5">
              <polygon points="5 3 19 12 5 21 5 3" />
            </svg>
          </div>
          <p className="text-sm text-[var(--color-text-muted)]">Your AI-edited video will appear here</p>
        </div>
      </div>
    );
  }

  const videoSrc = `${API_BASE_URL}${outputUrl}`;

  const togglePlay = () => {
    if (videoRef.current) {
      if (isPlaying) {
        videoRef.current.pause();
      } else {
        videoRef.current.play();
      }
      setIsPlaying(!isPlaying);
    }
  };

  const formatTime = (t: number) => {
    const m = Math.floor(t / 60);
    const s = Math.floor(t % 60);
    return `${m}:${s.toString().padStart(2, '0')}`;
  };

  return (
    <div className="video-container animate-fade-in">
      <div className="relative cursor-pointer" onClick={togglePlay}>
        <video
          ref={videoRef}
          src={videoSrc}
          className="w-full aspect-video"
          onTimeUpdate={() => setCurrentTime(videoRef.current?.currentTime || 0)}
          onLoadedMetadata={() => setDuration(videoRef.current?.duration || 0)}
          onPlay={() => setIsPlaying(true)}
          onPause={() => setIsPlaying(false)}
          onEnded={() => setIsPlaying(false)}
        />

        {/* Play/Pause overlay */}
        {!isPlaying && (
          <div className="absolute inset-0 flex items-center justify-center bg-black/30 transition-opacity">
            <div className="w-16 h-16 rounded-full gradient-accent flex items-center justify-center animate-pulse-glow">
              <svg width="24" height="24" viewBox="0 0 24 24" fill="white">
                <polygon points="6 3 20 12 6 21 6 3" />
              </svg>
            </div>
          </div>
        )}
      </div>

      {/* Controls */}
      <div className="px-4 py-3 flex items-center gap-3 bg-[var(--color-bg-secondary)]">
        <button onClick={togglePlay} className="shrink-0" type="button">
          {isPlaying ? (
            <svg width="16" height="16" viewBox="0 0 24 24" fill="var(--color-text-primary)">
              <rect x="6" y="4" width="4" height="16" /><rect x="14" y="4" width="4" height="16" />
            </svg>
          ) : (
            <svg width="16" height="16" viewBox="0 0 24 24" fill="var(--color-text-primary)">
              <polygon points="6 3 20 12 6 21 6 3" />
            </svg>
          )}
        </button>

        {/* Scrubber */}
        <div className="flex-1 relative h-1 bg-[var(--color-bg-elevated)] rounded-full cursor-pointer"
             onClick={(e) => {
               if (videoRef.current && duration) {
                 const rect = e.currentTarget.getBoundingClientRect();
                 const pct = (e.clientX - rect.left) / rect.width;
                 videoRef.current.currentTime = pct * duration;
               }
             }}>
          <div className="absolute top-0 left-0 h-full rounded-full gradient-accent"
               style={{ width: duration ? `${(currentTime / duration) * 100}%` : '0%' }} />
        </div>

        <span className="text-xs font-mono text-[var(--color-text-muted)] shrink-0">
          {formatTime(currentTime)} / {formatTime(duration)}
        </span>
      </div>
    </div>
  );
}
