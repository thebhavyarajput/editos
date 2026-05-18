import type { StylePresetOption, FormatOption } from '@/types';

export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
export const WS_BASE_URL = process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000';

export const STYLE_PRESETS: StylePresetOption[] = [
  { id: 'cinematic', label: 'Cinematic', icon: '🎬', description: 'Smooth, emotional, premium feel' },
  { id: 'fast_montage', label: 'Fast Montage', icon: '⚡', description: 'Quick cuts, high energy' },
  { id: 'luxury_ad', label: 'Luxury Ad', icon: '✨', description: 'Slow, confident, premium' },
  { id: 'viral_reel', label: 'Viral Reel', icon: '🔥', description: 'Hook-driven, trending style' },
  { id: 'emotional', label: 'Emotional', icon: '💫', description: 'Slow pacing, music swell' },
  { id: 'product_ad', label: 'Product Ad', icon: '🎯', description: 'Clean, focused, conversion-driven' },
];

export const FORMAT_OPTIONS: FormatOption[] = [
  { ratio: '16:9', label: 'YouTube', width: 1920, height: 1080, platform: 'YouTube / Widescreen' },
  { ratio: '9:16', label: 'TikTok', width: 1080, height: 1920, platform: 'TikTok / Reels / Shorts' },
  { ratio: '1:1', label: 'Square', width: 1080, height: 1080, platform: 'Instagram Feed' },
  { ratio: '4:5', label: 'Portrait', width: 1080, height: 1350, platform: 'Instagram / Facebook Feed' },
];

export const ACCEPTED_VIDEO_TYPES = [
  'video/mp4', 'video/quicktime', 'video/x-msvideo', 'video/webm', 'video/x-matroska'
];

export const ACCEPTED_VIDEO_EXTENSIONS = '.mp4,.mov,.avi,.webm,.mkv';

export const MAX_FILE_SIZE_MB = 500;

export const PROMPT_EXAMPLES = [
  'Edit this like a cinematic Apple commercial with smooth pacing',
  'Create a fast-paced gaming montage with beat-synced cuts',
  'Make this look like a luxury car advertisement — slow, premium',
  'Edit as a viral Instagram reel with a strong hook',
  'Use the exact same editing style as my reference video',
  'Create an emotional short film with slow pacing and music swell',
  'Make a 30-second product ad for TikTok with text overlays',
];

export const CLIP_COLORS = [
  '#6366f1', '#8b5cf6', '#ec4899', '#f43f5e',
  '#f97316', '#eab308', '#22c55e', '#06b6d4',
  '#3b82f6', '#a855f7', '#14b8a6', '#ef4444',
];
