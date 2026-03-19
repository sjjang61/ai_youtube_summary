import YouTube, { type YouTubeProps } from "react-youtube";
import { usePlayerStore } from "@/store/playerStore";

interface Props {
  videoId: string;
}

export default function YoutubePlayer({ videoId }: Props) {
  const setPlayer = usePlayerStore((s) => s.setPlayer);

  const opts: YouTubeProps["opts"] = {
    width: "100%",
    playerVars: { autoplay: 0 },
  };

  return (
    <YouTube
      videoId={videoId}
      opts={opts}
      onReady={(e) => setPlayer(e.target)}
      style={{ width: "100%", aspectRatio: "16/9" }}
    />
  );
}
