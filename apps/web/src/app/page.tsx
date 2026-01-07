'use client';

import { useRef, useCallback } from 'react';
import { Film, Sparkles, Zap, Layers } from 'lucide-react';
import { UploadZone } from '@/components/ai/UploadZone';
import { AIPanel } from '@/components/ai/AIPanel';
import { CutPreview } from '@/components/ai/CutPreview';
import { VideoPlayer, VideoPlayerRef } from '@/components/video';
import { SegmentTimeline } from '@/components/video';
import { useVideoStore } from '@/stores/videoStore';

export default function Home() {
  const { videoId, cuts } = useVideoStore();
  const playerRef = useRef<VideoPlayerRef>(null);

  const handleSegmentClick = useCallback((startTime: number) => {
    playerRef.current?.seekTo(startTime);
  }, []);

  return (
    <div className="h-screen flex flex-col bg-canvas overflow-hidden">
      {/* Top Bar */}
      <header className="flex-shrink-0 h-12 flex items-center justify-between px-4 border-b border-border/30 bg-surface/80 backdrop-blur-sm">
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-accent-primary to-accent-primary/60 flex items-center justify-center shadow-glow-sm">
              <Film className="w-4 h-4 text-canvas" />
            </div>
            <span className="text-sm font-semibold tracking-tight text-gradient">CutFlow AI</span>
          </div>
          <div className="w-px h-5 bg-border/50" />
          <span className="text-2xs text-text-muted font-mono">v0.1.0</span>
        </div>

        {videoId && (
          <div className="flex items-center gap-2">
            <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-accent-primary/10 border border-accent-primary/20">
              <span className="relative flex h-1.5 w-1.5">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-accent-primary opacity-75" />
                <span className="relative inline-flex rounded-full h-1.5 w-1.5 bg-accent-primary" />
              </span>
              <span className="text-2xs font-medium text-accent-primary">Ready</span>
            </div>
          </div>
        )}
      </header>

      {/* Main Content */}
      <main className="flex-1 flex overflow-hidden">
        {!videoId ? (
          /* Welcome / Upload State */
          <div className="flex-1 flex items-center justify-center p-8">
            <div className="w-full max-w-xl space-y-8 animate-fade-in">
              {/* Hero */}
              <div className="text-center space-y-3">
                <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-surface-elevated border border-border/50 text-2xs text-text-secondary">
                  <Sparkles className="w-3 h-3 text-accent-primary" />
                  <span>AI-Powered Video Editing</span>
                </div>
                <h1 className="text-3xl font-bold tracking-tight">
                  <span className="text-gradient">智能剪辑</span>
                  <span className="text-text-primary">，一键完成</span>
                </h1>
                <p className="text-text-secondary text-sm max-w-md mx-auto">
                  上传视频，AI 自动分析内容并生成精华片段。专业品质，极速出片。
                </p>
              </div>

              {/* Upload */}
              <UploadZone />

              {/* Features */}
              <div className="grid grid-cols-3 gap-3">
                {[
                  { icon: Sparkles, label: 'AI 分析', desc: '智能识别精彩片段' },
                  { icon: Zap, label: '极速处理', desc: '分钟级完成剪辑' },
                  { icon: Layers, label: '无损导出', desc: '保持原始画质' },
                ].map((item) => (
                  <div
                    key={item.label}
                    className="group p-3 rounded-lg bg-surface-elevated/50 border border-border/30 hover:border-border/60 transition-colors"
                  >
                    <item.icon className="w-4 h-4 text-accent-primary mb-2 group-hover:scale-110 transition-transform" />
                    <div className="text-xs font-medium text-text-primary">{item.label}</div>
                    <div className="text-2xs text-text-muted mt-0.5">{item.desc}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        ) : (
          /* Editor Layout */
          <>
            {/* Preview & Timeline Area */}
            <div className="flex-1 flex flex-col min-w-0 bg-canvas">
              {/* Video Preview */}
              <div className="flex-1 min-h-0 p-3 pb-2">
                <div className="h-full rounded-xl overflow-hidden bg-black shadow-float">
                  <VideoPlayer ref={playerRef} className="h-full" />
                </div>
              </div>

              {/* Timeline */}
              <div className="flex-shrink-0 px-3 pb-3">
                <div className="panel p-3">
                  <SegmentTimeline onSegmentClick={handleSegmentClick} />
                </div>
              </div>
            </div>

            {/* Right Sidebar */}
            <div className="w-[320px] flex-shrink-0 flex flex-col border-l border-border/30 bg-surface">
              {/* Controls */}
              <div className="flex-shrink-0 p-3 border-b border-border/30">
                <AIPanel />
              </div>

              {/* Cuts List */}
              {cuts.length > 0 && (
                <div className="flex-1 min-h-0 p-3">
                  <CutPreview onPreviewSegment={handleSegmentClick} />
                </div>
              )}
            </div>
          </>
        )}
      </main>
    </div>
  );
}
