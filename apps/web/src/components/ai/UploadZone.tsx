'use client';

import { useCallback, useState, useEffect } from 'react';
import { Upload, Film, FolderOpen, Clock, HardDrive } from 'lucide-react';
import { api, VideoInfo } from '@/lib/api';
import { useVideoStore } from '@/stores/videoStore';

export function UploadZone() {
  const [isDragging, setIsDragging] = useState(false);
  const [showExisting, setShowExisting] = useState(false);
  const [existingVideos, setExistingVideos] = useState<VideoInfo[]>([]);
  const [loadingList, setLoadingList] = useState(false);
  const { setVideo, setLoading, setError, isLoading } = useVideoStore();

  const loadExistingVideos = useCallback(async () => {
    setLoadingList(true);
    try {
      const videos = await api.listVideos();
      setExistingVideos(videos);
    } catch (err) {
      console.error('Failed to load videos:', err);
    } finally {
      setLoadingList(false);
    }
  }, []);

  useEffect(() => {
    if (showExisting && existingVideos.length === 0) {
      loadExistingVideos();
    }
  }, [showExisting, existingVideos.length, loadExistingVideos]);

  const handleUpload = useCallback(
    async (file: File) => {
      if (!file.type.startsWith('video/')) {
        setError('请上传视频文件');
        return;
      }
      setLoading(true);
      try {
        const result = await api.uploadVideo(file);
        setVideo(result.video_id, result.filename, result.duration || 0);
      } catch (err) {
        setError(err instanceof Error ? err.message : '上传失败');
      } finally {
        setLoading(false);
      }
    },
    [setVideo, setLoading, setError]
  );

  const handleSelectExisting = useCallback(
    (video: VideoInfo) => {
      setVideo(video.video_id, video.filename, video.duration || 0);
    },
    [setVideo]
  );

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setIsDragging(false);
      const file = e.dataTransfer.files[0];
      if (file) handleUpload(file);
    },
    [handleUpload]
  );

  const handleFileSelect = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (file) handleUpload(file);
    },
    [handleUpload]
  );

  const formatDuration = (seconds: number | null): string => {
    if (!seconds) return '--:--';
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${String(secs).padStart(2, '0')}`;
  };

  const formatSize = (bytes: number): string => {
    const mb = bytes / (1024 * 1024);
    return `${mb.toFixed(1)} MB`;
  };

  return (
    <div className="space-y-3">
      {/* Upload Area */}
      <div
        onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={handleDrop}
        className={`
          relative group cursor-pointer
          rounded-xl border-2 border-dashed p-8 text-center
          transition-all duration-300 ease-out
          ${isDragging 
            ? 'border-accent-primary bg-accent-primary/5 scale-[1.02]' 
            : 'border-border hover:border-border-focus/50 bg-surface-elevated/30'
          }
          ${isLoading ? 'pointer-events-none opacity-60' : ''}
        `}
      >
        <input
          type="file"
          accept="video/*"
          onChange={handleFileSelect}
          className="absolute inset-0 opacity-0 cursor-pointer"
          disabled={isLoading}
        />

        <div className="flex flex-col items-center gap-4">
          {isLoading ? (
            <div className="w-14 h-14 rounded-2xl bg-surface flex items-center justify-center">
              <div className="w-6 h-6 border-2 border-accent-primary/30 border-t-accent-primary rounded-full animate-spin" />
            </div>
          ) : (
            <div className={`
              w-14 h-14 rounded-2xl flex items-center justify-center
              transition-all duration-300
              ${isDragging 
                ? 'bg-accent-primary/20 scale-110' 
                : 'bg-surface group-hover:bg-surface-elevated'
              }
            `}>
              <Upload className={`w-6 h-6 transition-colors ${isDragging ? 'text-accent-primary' : 'text-text-muted group-hover:text-text-secondary'}`} />
            </div>
          )}

          <div>
            <p className="text-sm font-medium text-text-primary">
              {isLoading ? '上传中...' : isDragging ? '松开上传' : '拖放视频文件'}
            </p>
            <p className="text-xs text-text-muted mt-1">
              MP4, WebM, MOV · 最大 500MB
            </p>
          </div>
        </div>

        {/* Progress indicator */}
        {isLoading && (
          <div className="absolute bottom-0 left-0 right-0 h-1 bg-border/50 rounded-b-xl overflow-hidden">
            <div className="h-full w-full animate-shimmer" />
          </div>
        )}
      </div>

      {/* Actions */}
      <div className="flex gap-2">
        <button
          onClick={() => setShowExisting(!showExisting)}
          className={`
            flex-1 flex items-center justify-center gap-2 py-2.5 rounded-lg text-xs font-medium
            transition-all duration-200
            ${showExisting 
              ? 'bg-accent-primary/10 text-accent-primary border border-accent-primary/30' 
              : 'bg-surface-elevated text-text-secondary border border-border hover:border-border-focus/50 hover:text-text-primary'
            }
          `}
        >
          <FolderOpen className="w-3.5 h-3.5" />
          已上传的视频
        </button>
      </div>

      {/* Existing Videos */}
      {showExisting && (
        <div className="panel p-3 animate-slide-down">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-medium text-text-secondary">选择视频</span>
            <button
              onClick={loadExistingVideos}
              className="text-2xs text-text-muted hover:text-accent-primary transition-colors"
            >
              刷新
            </button>
          </div>

          {loadingList ? (
            <div className="flex items-center justify-center py-6">
              <div className="w-5 h-5 border-2 border-accent-primary/30 border-t-accent-primary rounded-full animate-spin" />
            </div>
          ) : existingVideos.length === 0 ? (
            <p className="text-center text-xs text-text-muted py-6">暂无视频</p>
          ) : (
            <div className="space-y-1.5 max-h-48 overflow-y-auto">
              {existingVideos.map((video) => (
                <button
                  key={video.video_id}
                  onClick={() => handleSelectExisting(video)}
                  className="w-full flex items-center gap-3 p-2.5 rounded-lg bg-canvas/50 hover:bg-canvas border border-transparent hover:border-border/50 transition-all text-left group"
                >
                  <div className="w-9 h-9 rounded-lg bg-accent-primary/10 flex items-center justify-center flex-shrink-0">
                    <Film className="w-4 h-4 text-accent-primary" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-xs font-medium text-text-primary truncate group-hover:text-accent-primary transition-colors">
                      {video.filename}
                    </p>
                    <div className="flex items-center gap-2 mt-0.5">
                      <span className="flex items-center gap-1 text-2xs text-text-muted">
                        <Clock className="w-2.5 h-2.5" />
                        {formatDuration(video.duration)}
                      </span>
                      <span className="flex items-center gap-1 text-2xs text-text-muted">
                        <HardDrive className="w-2.5 h-2.5" />
                        {formatSize(video.size)}
                      </span>
                    </div>
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
