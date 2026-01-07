'use client';

import { useState, useRef } from 'react';
import { Sparkles, Clock, Wand2, RotateCcw, ChevronDown } from 'lucide-react';
import { api } from '@/lib/api';
import { useVideoStore } from '@/stores/videoStore';

const DURATION_OPTIONS = [
  { label: '1min', value: '1min' },
  { label: '3min', value: '3min' },
  { label: '5min', value: '5min' },
  { label: '10min', value: '10min' },
];

const STYLE_OPTIONS = [
  { id: 'highlights', label: '精彩片段', icon: Sparkles },
  { id: 'summary', label: '内容摘要', icon: Clock },
  { id: 'compact', label: '紧凑剪辑', icon: Wand2 },
];

export function AIPanel() {
  const { videoId, filename, duration, setCuts, setLoading, setError, isLoading, reset } =
    useVideoStore();

  const [targetDuration, setTargetDuration] = useState('3min');
  const [style, setStyle] = useState('highlights');
  const [progress, setProgress] = useState('');
  const cancelRef = useRef<(() => void) | null>(null);

  const handleGenerate = async () => {
    if (!videoId) return;

    setLoading(true);
    setProgress('转录中...');

    try {
      // 1. 转录
      await new Promise<void>((resolve, reject) => {
        cancelRef.current = api.transcribeStream(videoId, {
          onProgress: (_, message) => setProgress(message),
          onResult: () => {
            setProgress('AI 分析中...');
            resolve();
          },
          onError: (error) => reject(new Error(error)),
        });
      });

      // 2. AI 剪辑（SSE 流式，不会超时）
      await new Promise<void>((resolve, reject) => {
        cancelRef.current = api.generateCutsStream(
          videoId,
          targetDuration,
          style,
          undefined,
          {
            onProgress: (_, message) => setProgress(message),
            onResult: (result) => {
              setCuts(result.cuts);
              resolve();
            },
            onError: (error) => reject(new Error(error)),
          }
        );
      });

      setProgress('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'AI 处理失败');
      setProgress('');
    } finally {
      setLoading(false);
      cancelRef.current = null;
    }
  };

  const formatDur = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;

  return (
    <div className="space-y-4">
      {/* File Info */}
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="text-xs font-medium text-text-primary truncate" title={filename || ''}>
            {filename}
          </p>
          <p className="text-2xs text-text-muted font-mono mt-0.5">
            {duration ? formatDur(duration) : '--:--'}
          </p>
        </div>
        <button
          onClick={reset}
          className="flex-shrink-0 p-1.5 rounded-md text-text-muted hover:text-text-primary hover:bg-canvas/50 transition-colors"
          title="重新选择"
        >
          <RotateCcw className="w-3.5 h-3.5" />
        </button>
      </div>

      {/* Duration */}
      <div className="space-y-2">
        <label className="text-2xs font-medium text-text-muted uppercase tracking-wider">
          目标时长
        </label>
        <div className="grid grid-cols-4 gap-1.5">
          {DURATION_OPTIONS.map((opt) => (
            <button
              key={opt.value}
              onClick={() => setTargetDuration(opt.value)}
              className={`
                py-2 rounded-md text-xs font-medium transition-all
                ${targetDuration === opt.value
                  ? 'bg-accent-primary text-canvas shadow-glow-sm'
                  : 'bg-canvas text-text-secondary hover:text-text-primary border border-border/50 hover:border-border'
                }
              `}
            >
              {opt.label}
            </button>
          ))}
        </div>
      </div>

      {/* Style */}
      <div className="space-y-2">
        <label className="text-2xs font-medium text-text-muted uppercase tracking-wider">
          剪辑风格
        </label>
        <div className="space-y-1.5">
          {STYLE_OPTIONS.map((opt) => {
            const isActive = style === opt.id;
            return (
              <button
                key={opt.id}
                onClick={() => setStyle(opt.id)}
                className={`
                  w-full flex items-center gap-3 px-3 py-2.5 rounded-lg transition-all text-left
                  ${isActive
                    ? 'bg-accent-secondary/10 border border-accent-secondary/30'
                    : 'bg-canvas/50 border border-border/30 hover:border-border/60'
                  }
                `}
              >
                <div className={`
                  w-7 h-7 rounded-md flex items-center justify-center
                  ${isActive ? 'bg-accent-secondary/20 text-accent-secondary' : 'bg-surface text-text-muted'}
                `}>
                  <opt.icon className="w-3.5 h-3.5" />
                </div>
                <span className={`text-xs font-medium ${isActive ? 'text-text-primary' : 'text-text-secondary'}`}>
                  {opt.label}
                </span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Generate Button */}
      <button
        onClick={handleGenerate}
        disabled={isLoading}
        className={`
          w-full py-3 rounded-lg font-semibold text-sm
          flex items-center justify-center gap-2
          transition-all duration-300
          ${isLoading
            ? 'bg-canvas text-text-muted cursor-not-allowed'
            : 'bg-gradient-to-r from-accent-primary via-accent-primary to-[#00ccdd] text-canvas shadow-glow hover:shadow-glow-lg'
          }
        `}
      >
        {isLoading ? (
          <>
            <div className="w-4 h-4 border-2 border-text-muted/30 border-t-accent-primary rounded-full animate-spin" />
            <span className="truncate">{progress || '处理中...'}</span>
          </>
        ) : (
          <>
            <Sparkles className="w-4 h-4" />
            开始智能剪辑
          </>
        )}
      </button>
    </div>
  );
}
