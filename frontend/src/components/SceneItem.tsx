import { Card, Tag, Typography } from "antd";
import { usePlayerStore } from "@/store/playerStore";
import type { Scene, Storyboard } from "@/types";
import SceneThumbnail from "./SceneThumbnail";

interface Props {
  scene: Scene;
  storyboard?: Storyboard | null;
}

export default function SceneItem({ scene, storyboard }: Props) {
  const seekTo = usePlayerStore((s) => s.seekTo);

  return (
    <Card
      hoverable
      onClick={() => seekTo(scene.start_seconds)}
      style={{ cursor: "pointer", marginBottom: 8 }}
      styles={{ body: { padding: "12px 16px" } }}
    >
      <div style={{ display: "flex", gap: 12, alignItems: "flex-start" }}>
        {/* 스토리보드 썸네일 */}
        {storyboard && (
          <SceneThumbnail storyboard={storyboard} startSeconds={scene.start_seconds} />
        )}

        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ marginBottom: 6 }}>
            <Tag color="blue">{scene.timestamp_label ?? `${scene.start_seconds}s`}</Tag>
            <Typography.Text strong>{scene.title}</Typography.Text>
          </div>
          <Typography.Paragraph
            type="secondary"
            ellipsis={{ rows: 2 }}
            style={{ marginBottom: scene.key_quote ? 6 : 0 }}
          >
            {scene.summary}
          </Typography.Paragraph>
          {scene.key_quote && (
            <div
              style={{
                borderLeft: "3px solid #1677ff",
                paddingLeft: 10,
                marginTop: 4,
              }}
            >
              <Typography.Text
                italic
                style={{ fontSize: 13, color: "#555" }}
              >
                "{scene.key_quote}"
              </Typography.Text>
            </div>
          )}
        </div>
      </div>
    </Card>
  );
}
