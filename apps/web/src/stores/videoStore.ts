import { create } from 'zustand';
import type { CutSegment, TranscriptSegment } from '@/types';

interface VideoState {
  videoId: string | null;
  filename: string | null;
  duration: number | null;
  videoUrl: string | null;
  currentTime: number;
  selectedCutIndex: number | null;
  transcript: TranscriptSegment[];
  cuts: CutSegment[];
  isLoading: boolean;
  error: string | null;

  setVideo: (videoId: string, filename: string, duration: number) => void;
  setVideoUrl: (url: string) => void;
  setCurrentTime: (time: number) => void;
  setSelectedCutIndex: (index: number | null) => void;
  setTranscript: (segments: TranscriptSegment[]) => void;
  setCuts: (cuts: CutSegment[]) => void;
  removeCut: (index: number) => void;
  reorderCuts: (fromIndex: number, toIndex: number) => void;
  setLoading: (loading: boolean) => void;
  setError: (error: string | null) => void;
  reset: () => void;
}

export const useVideoStore = create<VideoState>((set, get) => ({
  videoId: null,
  filename: null,
  duration: null,
  videoUrl: null,
  currentTime: 0,
  selectedCutIndex: null,
  transcript: [],
  cuts: [],
  isLoading: false,
  error: null,

  setVideo: (videoId, filename, duration) =>
    set({ 
      videoId, 
      filename, 
      duration, 
      videoUrl: `/api/v1/video/${videoId}/stream`,
      error: null 
    }),

  setVideoUrl: (videoUrl) => set({ videoUrl }),

  setCurrentTime: (currentTime) => set({ currentTime }),

  setSelectedCutIndex: (selectedCutIndex) => set({ selectedCutIndex }),

  setTranscript: (segments) => set({ transcript: segments }),

  setCuts: (cuts) => set({ cuts }),

  removeCut: (index) => {
    const { cuts, selectedCutIndex } = get();
    const newCuts = cuts.filter((_, i) => i !== index);
    set({ 
      cuts: newCuts,
      selectedCutIndex: selectedCutIndex === index ? null : 
        selectedCutIndex !== null && selectedCutIndex > index ? selectedCutIndex - 1 : selectedCutIndex
    });
  },

  reorderCuts: (fromIndex, toIndex) => {
    const { cuts } = get();
    const newCuts = [...cuts];
    const [removed] = newCuts.splice(fromIndex, 1);
    newCuts.splice(toIndex, 0, removed);
    set({ cuts: newCuts });
  },

  setLoading: (isLoading) => set({ isLoading }),

  setError: (error) => set({ error, isLoading: false }),

  reset: () =>
    set({
      videoId: null,
      filename: null,
      duration: null,
      videoUrl: null,
      currentTime: 0,
      selectedCutIndex: null,
      transcript: [],
      cuts: [],
      isLoading: false,
      error: null,
    }),
}));

