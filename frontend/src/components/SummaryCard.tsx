import { Card, Typography } from "antd";
import { useNavigate } from "react-router-dom";
import type { SummaryListItem } from "@/types";

interface Props {
  item: SummaryListItem;
}

export default function SummaryCard({ item }: Props) {
  const navigate = useNavigate();

  return (
    <Card
      hoverable
      onClick={() => navigate(`/summary/${item.summary_id}`)}
      style={{ cursor: "pointer" }}
    >
      <div style={{ display: "flex", gap: 16 }}>
        {item.thumbnail && (
          <img
            src={item.thumbnail}
            alt={item.title ?? ""}
            style={{ width: 120, height: 68, objectFit: "cover", borderRadius: 4, flexShrink: 0 }}
          />
        )}
        <div style={{ flex: 1, minWidth: 0 }}>
          <Typography.Text strong ellipsis style={{ display: "block" }}>
            {item.title ?? "제목 없음"}
          </Typography.Text>
          <Typography.Text type="secondary" style={{ fontSize: 12 }}>
            {item.channel}
          </Typography.Text>
          <Typography.Paragraph
            ellipsis={{ rows: 2 }}
            type="secondary"
            style={{ marginTop: 4, marginBottom: 0, fontSize: 13 }}
          >
            {item.overall_summary}
          </Typography.Paragraph>
        </div>
      </div>
    </Card>
  );
}
