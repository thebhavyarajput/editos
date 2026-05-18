'use client';
import { useState, useCallback } from 'react';
import { api } from '@/lib/api';
import type { ClipInfo } from '@/types';

export function useUpload() {
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);

  const uploadClips = useCallback(async (
    files: File[], projectId?: string
  ): Promise<{ projectId: string; clips: ClipInfo[] } | null> => {
    setIsUploading(true);
    setUploadProgress(0);
    setError(null);

    try {
      // Simulate progress since fetch doesn't support upload progress natively
      const progressInterval = setInterval(() => {
        setUploadProgress(prev => Math.min(prev + 10, 90));
      }, 200);

      const result = await api.uploadClips(files, projectId);
      clearInterval(progressInterval);
      setUploadProgress(100);

      setTimeout(() => {
        setIsUploading(false);
        setUploadProgress(0);
      }, 500);

      return { projectId: result.project_id, clips: result.clips };
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed');
      setIsUploading(false);
      return null;
    }
  }, []);

  const uploadReference = useCallback(async (
    file: File, projectId?: string
  ): Promise<{ projectId: string; reference: ClipInfo } | null> => {
    setIsUploading(true);
    setUploadProgress(0);
    setError(null);

    try {
      const progressInterval = setInterval(() => {
        setUploadProgress(prev => Math.min(prev + 15, 90));
      }, 200);

      const result = await api.uploadReference(file, projectId);
      clearInterval(progressInterval);
      setUploadProgress(100);

      setTimeout(() => {
        setIsUploading(false);
        setUploadProgress(0);
      }, 500);

      return {
        projectId: result.project_id,
        reference: result.reference!,
      };
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed');
      setIsUploading(false);
      return null;
    }
  }, []);

  return { uploadClips, uploadReference, isUploading, uploadProgress, error };
}
