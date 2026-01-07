export interface TranscriptSegment {
  start: string;
  end: string;
  text: string;
}

export interface CutSegment {
  start: string;
  end: string;
  reason: string;
  score: number;
}

export interface VideoUploadResponse {
  video_id: string;
  filename: string;
  size: number;
  duration: number | null;
  message: string;
}

export interface TranscribeResponse {
  video_id: string;
  segments: TranscriptSegment[];
  full_text: string;
  language: string;
  duration: number;
}

export interface CutResponse {
  video_id: string;
  cuts: CutSegment[];
  estimated_duration: string;
  original_duration: string;
  compression_ratio: number;
}

export interface ExportResponse {
  job_id: string;
  message: string;
}

export interface ExportStatus {
  job_id: string;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  progress: number;
  url?: string;
  error?: string;
}

