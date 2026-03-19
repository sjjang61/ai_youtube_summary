import type { Storyboard } from "@/types";

interface Props {
  storyboard: Storyboard;
  startSeconds: number;
}

export default function SceneThumbnail({ storyboard, startSeconds }: Props) {
  const framesPerSprite = storyboard.rows * storyboard.cols;
  const frameIndex = Math.floor(startSeconds / Math.max(storyboard.interval, 0.001));
  const spriteIndex = Math.min(
    Math.floor(frameIndex / framesPerSprite),
    storyboard.sprites.length - 1,
  );
  const localIndex = frameIndex % framesPerSprite;
  const row = Math.floor(localIndex / storyboard.cols);
  const col = localIndex % storyboard.cols;

  const spriteUrl = storyboard.sprites[spriteIndex];
  const { width, height, rows, cols } = storyboard;

  return (
    <div
      style={{
        width,
        height,
        flexShrink: 0,
        borderRadius: 6,
        overflow: "hidden",
        backgroundImage: `url(${spriteUrl})`,
        backgroundPosition: `-${col * width}px -${row * height}px`,
        backgroundSize: `${cols * width}px ${rows * height}px`,
        backgroundRepeat: "no-repeat",
        backgroundColor: "#1a1a1a",
      }}
    />
  );
}
