import { API_BASE_URL } from './constants';
import type { UploadResponse, JobStatusResponse, AspectRatio, StylePreset, TargetSoftware, ConnectorInfo } from '@/types';

class ApiClient {
  private baseUrl: string;

  constructor(baseUrl: string = API_BASE_URL) {
    this.baseUrl = baseUrl;
  }

  async uploadClips(files: File[], projectId?: string): Promise<UploadResponse> {
    const formData = new FormData();
    files.forEach(file => formData.append('files', file));

    const params = projectId ? `?project_id=${projectId}` : '';
    const res = await fetch(`${this.baseUrl}/api/upload/clips${params}`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) throw new Error(`Upload failed: ${res.statusText}`);
    return res.json();
  }

  async uploadReference(file: File, projectId?: string): Promise<UploadResponse> {
    const formData = new FormData();
    formData.append('file', file);

    const params = projectId ? `?project_id=${projectId}` : '';
    const res = await fetch(`${this.baseUrl}/api/upload/reference${params}`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) throw new Error(`Upload failed: ${res.statusText}`);
    return res.json();
  }

  async generateEdit(
    projectId: string, prompt: string,
    aspectRatio: AspectRatio = '16:9',
    stylePreset?: StylePreset,
    targetSoftware: TargetSoftware = 'ffmpeg'
  ): Promise<JobStatusResponse> {
    const res = await fetch(`${this.baseUrl}/api/project/generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        project_id: projectId,
        prompt,
        aspect_ratio: aspectRatio,
        style_preset: stylePreset || null,
        target_software: targetSoftware,
      }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || 'Generation failed');
    }
    return res.json();
  }

  async getJobStatus(jobId: string): Promise<JobStatusResponse> {
    const res = await fetch(`${this.baseUrl}/api/project/${jobId}/status`);
    if (!res.ok) throw new Error(`Status check failed: ${res.statusText}`);
    return res.json();
  }

  async getConnectors(): Promise<{ connectors: ConnectorInfo[]; default: string }> {
    const res = await fetch(`${this.baseUrl}/api/connectors`);
    if (!res.ok) throw new Error('Failed to fetch connectors');
    return res.json();
  }

  getExportUrl(jobId: string): string {
    return `${this.baseUrl}/api/export/${jobId}`;
  }

  getDownloadUrl(jobId: string): string {
    return `${this.baseUrl}/api/export/${jobId}/download`;
  }

  getFcpxmlDownloadUrl(jobId: string): string {
    return `${this.baseUrl}/api/export/${jobId}/download`;
  }
}

export const api = new ApiClient();
