import { create } from "zustand";

interface YouTubePlayerRef {
  seekTo: (seconds: number, allowSeekAhead: boolean) => void;
  playVideo: () => void;
}

interface PlayerStore {
  player: YouTubePlayerRef | null;
  setPlayer: (player: YouTubePlayerRef) => void;
  seekTo: (seconds: number) => void;
}

export const usePlayerStore = create<PlayerStore>((set, get) => ({
  player: null,
  setPlayer: (player) => set({ player }),
  seekTo: (seconds) => {
    const { player } = get();
    if (player) {
      player.seekTo(seconds, true);
      player.playVideo();
    }
  },
}));
