/* TypeScript interfaces for FrameAI */

export type AspectRatio = '16:9' | '9:16' | '1:1' | '4:5';

export type JobStatus = 'idle' | 'uploading' | 'analyzing' | 'planning' | 'rendering' | 'complete' | 'error';

export type StylePreset = 'cinematic' | 'fast_montage' | 'luxury_ad' | 'viral_reel' | 'emotional' | 'product_ad';

export type TargetSoftware = 'ffmpeg' | 'fcpxml' | 'premiere' | 'davinci';

export interface ConnectorInfo {
  name: TargetSoftware;
  display_name: string;
  available: boolean;
  availability: 'available' | 'unavailable' | 'error' | 'not_checked';
  requires_app: boolean;
  message: string;
  version: string | null;
  output_formats: string[];
}


export interface ClipInfo {
  id: string;
  filename: string;
  status: string;
  duration?: number;
  resolution?: string;
  thumbnail?: string;
}

export interface UploadResponse {
  project_id: string;
  clips: ClipInfo[];
  reference?: ClipInfo;
  message: string;
}

export interface Cut {
  clip: string;
  in: number;
  out: number;
  transition: string;
  effect: string | null;
  beat_sync: boolean;
}

export interface Caption {
  text: string;
  start: number;
  end: number;
  style: string;
}

export interface SoundEffect {
  type: string;
  at: number;
}

export interface EditPlan {
  total_duration: number;
  aspect_ratio: string;
  style_summary: string;
  color_grade: string;
  bpm: number | null;
  cuts: Cut[];
  beat_sync_points: number[];
  captions: Caption[];
  sound_effects: SoundEffect[];
  music_track: string | null;
  ai_explanation: string;
}

export interface JobStatusResponse {
  job_id: string;
  status: JobStatus;
  progress: number;
  message: string;
  edit_plan: EditPlan | null;
  ai_explanation: string;
  output_url: string | null;
  error: string | null;
}

export interface ProjectState {
  projectId: string | null;
  clips: ClipInfo[];
  reference: ClipInfo | null;
  status: JobStatus;
  jobId: string | null;
  editPlan: EditPlan | null;
  aiExplanation: string;
  progress: number;
  progressMessage: string;
  outputUrl: string | null;
  error: string | null;
}

export interface StylePresetOption {
  id: StylePreset;
  label: string;
  icon: string;
  description: string;
}

export interface FormatOption {
  ratio: AspectRatio;
  label: string;
  width: number;
  height: number;
  platform: string;
}

export interface RenderProgressMessage {
  job_id: string;
  status: string;
  progress: number;
  step: string;
  message: string;
}
