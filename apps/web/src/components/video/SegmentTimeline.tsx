'use client';

import { useCallback, useRef, useMemo } from 'react';
import { useVideoStore } from '@/stores/videoStore';
import type { CutSegment } from '@/types';

interface SegmentTimelineProps {
  onSegmentClick?: (startTime: number) => void;
}

export function SegmentTimeline({ onSegmentClick }: SegmentTimelineProps) {
  const { duration, cuts, currentTime, selectedCutIndex, setSelectedCutIndex } = useVideoStore();
  const trackRef = useRef<HTMLDivElement>(null);

  const handleTrackClick = useCallback(
    (e: React.MouseEvent<HTMLDivElement>) => {
      if (trackRef.current && duration) {
        const rect = trackRef.current.getBoundingClientRect();
        const percent = (e.clientX - rect.left) / rect.width;
        const time = percent * duration;
        onSegmentClick?.(time);
      }
    },
    [duration, onSegmentClick]
  );

  const handleSegmentClick = useCallback(
    (cut: CutSegment, index: number, e: React.MouseEvent) => {
      e.stopPropagation();
      setSelectedCutIndex(index);
      onSegmentClick?.(parseTime(cut.start));
    },
    [onSegmentClick, setSelectedCutIndex]
  );

  const playheadPos = useMemo(
    () => (duration && duration > 0 ? (currentTime / duration) * 100 : 0),
    [currentTime, duration]
  );

  const timeMarkers = useMemo(() => {
    if (!duration) return [];
    const markers: { time: number; label: string }[] = [];
    const interval = duration > 600 ? 60 : duration > 120 ? 30 : 10;
    for (let t = 0; t <= duration; t += interval) {
      markers.push({ time: t, label: formatTime(t) });
    }
    return markers;
  }, [duration]);

  if (!duration) {
    return (
      <div className="h-20 flex items-center justify-center text-text-muted text-xs">
        加载视频以查看时间轴
      </div>
    );
  }

  return (
    <div className="space-y-2">
      {/* Time Markers */}
      <div className="relative h-4 text-2xs font-mono text-text-disabled select-none">
        {timeMarkers.map((m) => (
          <span
            key={m.time}
            className="absolute -translate-x-1/2"
            style={{ left: `${(m.time / duration) * 100}%` }}
          >
            {m.label}
          </span>
        ))}
      </div>

      {/* Timeline Track */}
      <div
        ref={trackRef}
        onClick={handleTrackClick}
        className="relative h-14 bg-canvas rounded-lg cursor-pointer overflow-hidden group"
      >
        {/* Background Grid */}
        <div className="absolute inset-0 opacity-20">
          {Array.from({ length: Math.ceil(duration / 10) }).map((_, i) => (
            <div
              key={i}
              className="absolute top-0 bottom-0 w-px bg-border"
              style={{ left: `${(i * 10 / duration) * 100}%` }}
            />
          ))}
        </div>

        {/* Cut Segments */}
        {cuts.map((cut, i) => {
          const startPct = (parseTime(cut.start) / duration) * 100;
          const endPct = (parseTime(cut.end) / duration) * 100;
          const isSelected = selectedCutIndex === i;

          return (
            <div
              key={i}
              onClick={(e) => handleSegmentClick(cut, i, e)}
              className={`
                absolute top-2 bottom-2 rounded-md
                transition-all duration-150 cursor-pointer
                ${isSelected
                  ? 'ring-2 ring-accent-primary z-10 bg-accent-primary/30'
                  : 'bg-accent-secondary/40 hover:bg-accent-secondary/60'
                }
              `}
              style={{
                left: `${startPct}%`,
                width: `${endPct - startPct}%`,
              }}
            >
              {/* Segment Label */}
              <div className="absolute inset-0 flex items-center justify-center overflow-hidden">
                <span className={`
                  text-2xs font-bold px-1 truncate
                  ${isSelected ? 'text-accent-primary' : 'text-white/80'}
                `}>
                  {i + 1}
                </span>
              </div>
              
              {/* Resize Handles */}
              <div className="absolute left-0 top-0 bottom-0 w-1 bg-white/0 hover:bg-white/30 cursor-ew-resize rounded-l-md" />
              <div className="absolute right-0 top-0 bottom-0 w-1 bg-white/0 hover:bg-white/30 cursor-ew-resize rounded-r-md" />
            </div>
          );
        })}

        {/* Playhead */}
        <div
          className="absolute top-0 bottom-0 w-0.5 bg-accent-primary z-20 pointer-events-none"
          style={{ left: `${playheadPos}%` }}
        >
          {/* Playhead Top */}
          <div className="absolute -top-0.5 left-1/2 -translate-x-1/2 w-3 h-2 bg-accent-primary rounded-b-sm shadow-glow-sm" />
          {/* Glow */}
          <div className="absolute inset-y-0 -left-0.5 w-1.5 bg-accent-primary/30 blur-sm" />
        </div>

        {/* Hover Line */}
        <div className="absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none">
          <div className="absolute top-0 bottom-0 w-px bg-white/30" style={{ left: '50%' }} />
        </div>
      </div>

      {/* Info */}
      <div className="flex items-center justify-between text-2xs">
        <span className="font-mono text-text-muted">
          <span className="text-accent-primary">{formatTime(currentTime)}</span>
          <span className="text-text-disabled mx-1">/</span>
          <span className="text-text-secondary">{formatTime(duration)}</span>
        </span>
        {cuts.length > 0 && (
          <span className="text-text-muted">
            {cuts.length} 个片段 · 
            <span className="text-accent-secondary ml-1">
              {formatTime(cuts.reduce((a, c) => a + parseTime(c.end) - parseTime(c.start), 0))}
            </span>
          </span>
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

function formatTime(s: number): string {
  const m = Math.floor(s / 60);
  const sec = Math.floor(s % 60);
  return `${m}:${String(sec).padStart(2, '0')}`;
}
