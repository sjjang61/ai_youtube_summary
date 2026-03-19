import { Typography } from "antd";
import SceneItem from "./SceneItem";
import type { Scene, Storyboard } from "@/types";

interface Props {
  scenes: Scene[];
  storyboard?: Storyboard | null;
}

export default function SceneList({ scenes, storyboard }: Props) {
  return (
    <div>
      <Typography.Title level={5} style={{ marginBottom: 12 }}>
        장면별 요약
      </Typography.Title>
      {scenes.map((scene) => (
        <SceneItem key={scene.id} scene={scene} storyboard={storyboard} />
      ))}
    </div>
  );
}
