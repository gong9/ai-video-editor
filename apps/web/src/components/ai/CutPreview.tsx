'use client';

import { useState } from 'react';
import { Download, Eye, GripVertical, Trash2, Clock, CheckCircle2 } from 'lucide-react';
import { api } from '@/lib/api';
import { useVideoStore } from '@/stores/videoStore';

interface CutPreviewProps {
  onPreviewSegment?: (startTime: number, index: number) => void;
}

export function CutPreview({ onPreviewSegment }: CutPreviewProps) {
  const { videoId, cuts, selectedCutIndex, setSelectedCutIndex, removeCut, reorderCuts } =
    useVideoStore();
  const [exporting, setExporting] = useState(false);
  const [exportUrl, setExportUrl] = useState<string | null>(null);
  const [dragIndex, setDragIndex] = useState<number | null>(null);
  const [dragOverIndex, setDragOverIndex] = useState<number | null>(null);

  const totalDuration = cuts.reduce((acc, cut) => {
    return acc + (parseTime(cut.end) - parseTime(cut.start));
  }, 0);

  const handleExport = async () => {
    if (!videoId) return;
    setExporting(true);
    
    // 使用 SSE 流式导出，不会超时
    api.exportVideoStream(videoId, cuts, 'mp4', {
      onProgress: (stage, message, percent) => {
        console.log(`[Export] ${stage}: ${message} ${percent ?? ''}%`);
      },
      onResult: (result) => {
        // 导出完成后获取下载 URL
        const checkStatus = async () => {
          const status = await api.getExportStatus(result.job_id);
          if (status.status === 'completed' && status.url) {
            setExportUrl(status.url);
            setExporting(false);
          } else if (status.status === 'failed') {
            console.error('Export failed:', status.error);
            setExporting(false);
          } else {
            setTimeout(checkStatus, 1000);
          }
        };
        checkStatus();
      },
      onError: (error) => {
        console.error('Export failed:', error);
        setExporting(false);
      },
    });
  };

  const handlePreview = (index: number) => {
    const cut = cuts[index];
    setSelectedCutIndex(index);
    onPreviewSegment?.(parseTime(cut.start), index);
  };

  const handleDragStart = (e: React.DragEvent, index: number) => {
    setDragIndex(index);
    e.dataTransfer.effectAllowed = 'move';
  };

  const handleDragOver = (e: React.DragEvent, index: number) => {
    e.preventDefault();
    if (dragIndex !== null && dragIndex !== index) setDragOverIndex(index);
  };

  const handleDragEnd = () => {
    if (dragIndex !== null && dragOverIndex !== null && dragIndex !== dragOverIndex) {
      reorderCuts(dragIndex, dragOverIndex);
    }
    setDragIndex(null);
    setDragOverIndex(null);
  };

  if (cuts.length === 0) return null;

  return (
    <div className="h-full flex flex-col">
      {/* Header */}
      <div className="flex-shrink-0 flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <span className="text-xs font-medium text-text-primary">剪辑方案</span>
          <span className="badge-cyan">{cuts.length}</span>
        </div>
        <div className="flex items-center gap-1.5 text-2xs text-text-muted font-mono">
          <Clock className="w-3 h-3" />
          {formatDuration(totalDuration)}
        </div>
      </div>

      {/* List */}
      <div className="flex-1 overflow-y-auto space-y-1 pr-1 -mr-1">
        {cuts.map((cut, i) => {
          const isActive = selectedCutIndex === i;
          const dur = parseTime(cut.end) - parseTime(cut.start);
          
          return (
            <div
              key={i}
              draggable
              onDragStart={(e) => handleDragStart(e, i)}
              onDragOver={(e) => handleDragOver(e, i)}
              onDragEnd={handleDragEnd}
              onClick={() => handlePreview(i)}
              className={`
                group flex items-center gap-2 p-2 rounded-lg cursor-pointer
                transition-all duration-150
                ${isActive
                  ? 'bg-accent-primary/10 ring-1 ring-accent-primary/30'
                  : 'bg-canvas/30 hover:bg-canvas/60'
                }
                ${dragIndex === i ? 'opacity-50' : ''}
                ${dragOverIndex === i ? 'ring-1 ring-accent-primary/50' : ''}
              `}
            >
              {/* Drag */}
              <GripVertical className="w-3 h-3 text-text-disabled cursor-grab active:cursor-grabbing" />
              
              {/* Number */}
              <div className={`
                w-5 h-5 rounded flex items-center justify-center text-2xs font-bold
                ${isActive ? 'bg-accent-primary text-canvas' : 'bg-accent-secondary/80 text-canvas'}
              `}>
                {i + 1}
              </div>

              {/* Info */}
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-1 text-2xs font-mono">
                  <span className={isActive ? 'text-accent-primary' : 'text-text-secondary'}>
                    {cut.start.slice(3)}
                  </span>
                  <span className="text-text-disabled">→</span>
                  <span className={isActive ? 'text-accent-primary' : 'text-text-secondary'}>
                    {cut.end.slice(3)}
                  </span>
                  <span className="text-text-disabled">({formatDuration(dur)})</span>
                </div>
                <p className="text-2xs text-text-muted truncate mt-0.5">{cut.reason}</p>
              </div>

              {/* Score */}
              <div className="text-2xs font-semibold text-accent-success">
                {Math.round(cut.score * 100)}%
              </div>

              {/* Actions */}
              <div className="flex items-center gap-0.5 opacity-0 group-hover:opacity-100 transition-opacity">
                <button
                  onClick={(e) => { e.stopPropagation(); handlePreview(i); }}
                  className="p-1 rounded hover:bg-accent-primary/20 text-text-muted hover:text-accent-primary"
                >
                  <Eye className="w-3 h-3" />
                </button>
                <button
                  onClick={(e) => { e.stopPropagation(); removeCut(i); }}
                  className="p-1 rounded hover:bg-accent-danger/20 text-text-muted hover:text-accent-danger"
                >
                  <Trash2 className="w-3 h-3" />
                </button>
              </div>
            </div>
          );
        })}
      </div>

      {/* Export Button */}
      <div className="flex-shrink-0 mt-3 space-y-2">
        {exportUrl && (
          <a
            href={exportUrl}
            download
            onClick={() => setTimeout(() => setExportUrl(null), 100)}
            className="w-full py-2.5 rounded-lg font-medium text-sm bg-accent-success text-canvas flex items-center justify-center gap-2 hover:brightness-110 transition-all"
          >
            <CheckCircle2 className="w-4 h-4" />
            下载视频
          </a>
        )}
        {!exporting && (
          <button
            onClick={handleExport}
            className="w-full py-2.5 rounded-lg font-medium text-sm flex items-center justify-center gap-2 transition-all bg-gradient-to-r from-accent-secondary to-[#ffcc00] text-canvas hover:brightness-110"
          >
            <Download className="w-4 h-4" />
            {exportUrl ? '重新导出' : '下载视频'}
          </button>
        )}
        {exporting && (
          <button
            disabled
            className="w-full py-2.5 rounded-lg font-medium text-sm flex items-center justify-center gap-2 bg-canvas text-text-muted"
          >
            <div className="w-4 h-4 border-2 border-text-muted/30 border-t-accent-secondary rounded-full animate-spin" />
            导出中...
          </button>
        )}
      </div>
    </div>
  );
}

function parseTime(time: string): number {
  const parts = time.split(':').map(Number);
  if (parts.length === 3) return parts[0] * 3600 + parts[1] * 60 + parts[2];
  if (parts.length === 2) return parts[0] * 60 + parts[1];
  return parts[0];
}

function formatDuration(s: number): string {
  const m = Math.floor(s / 60);
  const sec = Math.floor(s % 60);
  return `${m}:${String(sec).padStart(2, '0')}`;
}
