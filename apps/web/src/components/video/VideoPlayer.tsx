'use client';

import {
  forwardRef,
  useImperativeHandle,
  useRef,
  useState,
  useEffect,
  useCallback,
} from 'react';
import { Play, Pause, Volume2, VolumeX, Maximize, SkipBack, SkipForward } from 'lucide-react';
import { useVideoStore } from '@/stores/videoStore';

export interface VideoPlayerRef {
  seekTo: (time: number) => void;
  getCurrentTime: () => number;
}

interface VideoPlayerProps {
  className?: string;
}

export const VideoPlayer = forwardRef<VideoPlayerRef, VideoPlayerProps>(
  function VideoPlayer({ className = '' }, ref) {
    const videoRef = useRef<HTMLVideoElement>(null);
    const progressRef = useRef<HTMLDivElement>(null);
    const { videoUrl, setCurrentTime } = useVideoStore();

    const [isPlaying, setIsPlaying] = useState(false);
    const [isMuted, setIsMuted] = useState(false);
    const [duration, setDuration] = useState(0);
    const [currentTime, setLocalCurrentTime] = useState(0);
    const [buffered, setBuffered] = useState(0);
    const [showControls, setShowControls] = useState(true);
    const controlsTimeout = useRef<NodeJS.Timeout>();

    useImperativeHandle(ref, () => ({
      seekTo: (time: number) => {
        if (videoRef.current) {
          videoRef.current.currentTime = time;
          setLocalCurrentTime(time);
          setCurrentTime(time);
        }
      },
      getCurrentTime: () => videoRef.current?.currentTime || 0,
    }));

    const handleTimeUpdate = useCallback(() => {
      if (videoRef.current) {
        const time = videoRef.current.currentTime;
        setLocalCurrentTime(time);
        setCurrentTime(time);
        
        if (videoRef.current.buffered.length > 0) {
          const bufferedEnd = videoRef.current.buffered.end(videoRef.current.buffered.length - 1);
          setBuffered((bufferedEnd / videoRef.current.duration) * 100);
        }
      }
    }, [setCurrentTime]);

    const togglePlay = useCallback(() => {
      if (videoRef.current) {
        if (isPlaying) {
          videoRef.current.pause();
        } else {
          videoRef.current.play();
        }
        setIsPlaying(!isPlaying);
      }
    }, [isPlaying]);

    const skip = useCallback((seconds: number) => {
      if (videoRef.current) {
        videoRef.current.currentTime = Math.max(0, Math.min(duration, videoRef.current.currentTime + seconds));
      }
    }, [duration]);

    const handleProgressClick = useCallback((e: React.MouseEvent<HTMLDivElement>) => {
      if (progressRef.current && videoRef.current && duration > 0) {
        const rect = progressRef.current.getBoundingClientRect();
        const percent = (e.clientX - rect.left) / rect.width;
        const newTime = percent * duration;
        videoRef.current.currentTime = newTime;
        setLocalCurrentTime(newTime);
        setCurrentTime(newTime);
      }
    }, [duration, setCurrentTime]);

    const toggleMute = useCallback(() => {
      if (videoRef.current) {
        videoRef.current.muted = !isMuted;
        setIsMuted(!isMuted);
      }
    }, [isMuted]);

    const toggleFullscreen = useCallback(() => {
      const container = videoRef.current?.parentElement?.parentElement;
      if (container) {
        if (document.fullscreenElement) {
          document.exitFullscreen();
        } else {
          container.requestFullscreen();
        }
      }
    }, []);

    const handleMouseMove = useCallback(() => {
      setShowControls(true);
      if (controlsTimeout.current) clearTimeout(controlsTimeout.current);
      if (isPlaying) {
        controlsTimeout.current = setTimeout(() => setShowControls(false), 2500);
      }
    }, [isPlaying]);

    useEffect(() => {
      return () => {
        if (controlsTimeout.current) clearTimeout(controlsTimeout.current);
      };
    }, []);

    const formatTime = (s: number) => {
      const m = Math.floor(s / 60);
      const sec = Math.floor(s % 60);
      return `${m}:${String(sec).padStart(2, '0')}`;
    };

    const progress = duration > 0 ? (currentTime / duration) * 100 : 0;

    if (!videoUrl) {
      return (
        <div className={`${className} flex items-center justify-center bg-black`}>
          <p className="text-text-muted text-sm">视频未加载</p>
        </div>
      );
    }

    return (
      <div
        className={`${className} relative group bg-black`}
        onMouseMove={handleMouseMove}
        onMouseLeave={() => isPlaying && setShowControls(false)}
      >
        <video
          ref={videoRef}
          src={videoUrl}
          className="w-full h-full object-contain"
          onTimeUpdate={handleTimeUpdate}
          onLoadedMetadata={() => setDuration(videoRef.current?.duration || 0)}
          onPlay={() => setIsPlaying(true)}
          onPause={() => setIsPlaying(false)}
          onEnded={() => setIsPlaying(false)}
          onClick={togglePlay}
        />

        {/* Center Play Button */}
        {!isPlaying && (
          <button
            onClick={togglePlay}
            className="absolute inset-0 flex items-center justify-center bg-black/30 backdrop-blur-sm opacity-0 group-hover:opacity-100 transition-opacity"
          >
            <div className="w-16 h-16 rounded-full bg-accent-primary/90 flex items-center justify-center shadow-glow-lg transition-transform hover:scale-110">
              <Play className="w-6 h-6 text-canvas ml-1" />
            </div>
          </button>
        )}

        {/* Controls Bar */}
        <div
          className={`
            absolute bottom-0 left-0 right-0 p-3
            bg-gradient-to-t from-black/80 via-black/40 to-transparent
            transition-opacity duration-300
            ${showControls || !isPlaying ? 'opacity-100' : 'opacity-0'}
          `}
        >
          {/* Progress Bar */}
          <div
            ref={progressRef}
            onClick={handleProgressClick}
            className="relative h-1 bg-white/20 rounded-full mb-3 cursor-pointer group/progress"
          >
            {/* Buffered */}
            <div
              className="absolute h-full bg-white/20 rounded-full"
              style={{ width: `${buffered}%` }}
            />
            {/* Progress */}
            <div
              className="absolute h-full bg-accent-primary rounded-full transition-all"
              style={{ width: `${progress}%` }}
            />
            {/* Thumb */}
            <div
              className="absolute top-1/2 -translate-y-1/2 w-3 h-3 bg-accent-primary rounded-full shadow-glow-sm scale-0 group-hover/progress:scale-100 transition-transform"
              style={{ left: `calc(${progress}% - 6px)` }}
            />
          </div>

          {/* Controls */}
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <button onClick={() => skip(-10)} className="p-1.5 rounded-lg text-white/70 hover:text-white hover:bg-white/10 transition-all">
                <SkipBack className="w-4 h-4" />
              </button>
              <button
                onClick={togglePlay}
                className="p-2 rounded-lg bg-white/10 text-white hover:bg-white/20 transition-all"
              >
                {isPlaying ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4 ml-0.5" />}
              </button>
              <button onClick={() => skip(10)} className="p-1.5 rounded-lg text-white/70 hover:text-white hover:bg-white/10 transition-all">
                <SkipForward className="w-4 h-4" />
              </button>
            </div>

            <div className="flex items-center gap-3">
              <span className="text-xs font-mono text-white/80">
                <span className="text-accent-primary">{formatTime(currentTime)}</span>
                <span className="text-white/40 mx-1">/</span>
                <span>{formatTime(duration)}</span>
              </span>

              <div className="flex items-center gap-1">
                <button onClick={toggleMute} className="p-1.5 rounded-lg text-white/70 hover:text-white hover:bg-white/10 transition-all">
                  {isMuted ? <VolumeX className="w-4 h-4" /> : <Volume2 className="w-4 h-4" />}
                </button>
                <button onClick={toggleFullscreen} className="p-1.5 rounded-lg text-white/70 hover:text-white hover:bg-white/10 transition-all">
                  <Maximize className="w-4 h-4" />
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }
);
