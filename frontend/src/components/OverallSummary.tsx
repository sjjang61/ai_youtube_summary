import { Card, Typography } from "antd";

interface Props {
  summary: string;
}

export default function OverallSummary({ summary }: Props) {
  return (
    <Card
      title={
        <Typography.Text strong style={{ fontSize: 16 }}>
          전체 요약
        </Typography.Text>
      }
      style={{ background: "#f6ffed", borderColor: "#b7eb8f" }}
    >
      <Typography.Paragraph style={{ marginBottom: 0, lineHeight: 1.8 }}>
        {summary}
      </Typography.Paragraph>
    </Card>
  );
}
