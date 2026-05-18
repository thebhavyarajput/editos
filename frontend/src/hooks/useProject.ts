'use client';
import { useState, useCallback } from 'react';
import { api } from '@/lib/api';
import type { ProjectState, ClipInfo, AspectRatio, StylePreset } from '@/types';

const initialState: ProjectState = {
  projectId: null,
  clips: [],
  reference: null,
  status: 'idle',
  jobId: null,
  editPlan: null,
  aiExplanation: '',
  progress: 0,
  progressMessage: '',
  outputUrl: null,
  error: null,
};

export function useProject() {
  const [state, setState] = useState<ProjectState>(initialState);

  const setProjectId = useCallback((id: string) => {
    setState(prev => ({ ...prev, projectId: id }));
  }, []);

  const addClips = useCallback((clips: ClipInfo[], projectId: string) => {
    setState(prev => ({
      ...prev,
      projectId,
      clips: [...prev.clips, ...clips],
      status: 'analyzing',
    }));
  }, []);

  const setReference = useCallback((ref: ClipInfo, projectId: string) => {
    setState(prev => ({
      ...prev,
      projectId,
      reference: ref,
      status: prev.clips.length > 0 ? 'analyzing' : prev.status,
    }));
  }, []);

  const pollJobStatus = useCallback(async (jobId: string) => {
    const poll = async () => {
      try {
        const status = await api.getJobStatus(jobId);

        setState(prev => ({
          ...prev,
          status: status.status as ProjectState['status'],
          progress: status.progress,
          progressMessage: status.message,
          editPlan: status.edit_plan,
          aiExplanation: status.ai_explanation,
          outputUrl: status.output_url,
          error: status.error,
        }));

        if (status.status !== 'complete' && status.status !== 'error') {
          setTimeout(poll, 1000);
        }
      } catch {
        setTimeout(poll, 2000);
      }
    };

    poll();
  }, []);

  const generate = useCallback(async (
    prompt: string,
    aspectRatio: AspectRatio = '16:9',
    stylePreset?: StylePreset,
    targetSoftware: import('@/types').TargetSoftware = 'ffmpeg'
  ) => {
    if (!state.projectId) return;

    setState(prev => ({
      ...prev,
      status: 'planning',
      error: null,
      progress: 0,
      progressMessage: 'AI is generating your edit plan...',
    }));

    try {
      const result = await api.generateEdit(
        state.projectId, prompt, aspectRatio, stylePreset, targetSoftware
      );

      setState(prev => ({
        ...prev,
        jobId: result.job_id,
        status: 'planning',
      }));

      // Start polling for status
      pollJobStatus(result.job_id);
    } catch (err) {
      setState(prev => ({
        ...prev,
        status: 'error',
        error: err instanceof Error ? err.message : 'Generation failed',
      }));
    }
  }, [state.projectId, pollJobStatus]);

  const reset = useCallback(() => {
    setState(initialState);
  }, []);

  return { state, setProjectId, addClips, setReference, generate, reset };
}
