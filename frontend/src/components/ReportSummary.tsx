import { Card, Typography } from "antd";
import { FileTextOutlined } from "@ant-design/icons";

interface Props {
  report: string;
}

export default function ReportSummary({ report }: Props) {
  // ## 헤더, - 불릿, 빈 줄 기반으로 간단히 렌더링
  const lines = report.split("\n");

  return (
    <Card
      title={
        <span>
          <FileTextOutlined style={{ marginRight: 8 }} />
          상세 보고서
        </span>
      }
      style={{ marginBottom: 16 }}
    >
      <div style={{ lineHeight: 1.8 }}>
        {lines.map((line, i) => {
          if (line.startsWith("## ")) {
            return (
              <Typography.Title key={i} level={5} style={{ marginTop: i === 0 ? 0 : 16, marginBottom: 6 }}>
                {line.slice(3)}
              </Typography.Title>
            );
          }
          if (line.startsWith("### ")) {
            return (
              <Typography.Text key={i} strong style={{ display: "block", marginTop: 10, marginBottom: 4 }}>
                {line.slice(4)}
              </Typography.Text>
            );
          }
          if (line.startsWith("- ")) {
            return (
              <div key={i} style={{ display: "flex", gap: 8, marginBottom: 4 }}>
                <span style={{ color: "#1677ff", flexShrink: 0 }}>•</span>
                <Typography.Text>{line.slice(2)}</Typography.Text>
              </div>
            );
          }
          if (line.trim() === "") {
            return <div key={i} style={{ height: 8 }} />;
          }
          return (
            <Typography.Paragraph key={i} style={{ marginBottom: 4 }}>
              {line}
            </Typography.Paragraph>
          );
        })}
      </div>
    </Card>
  );
}
