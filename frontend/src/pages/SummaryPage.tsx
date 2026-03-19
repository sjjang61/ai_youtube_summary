import { useParams, Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Spin, Typography, Alert, Button, Space } from "antd";
import { ArrowLeftOutlined, ClockCircleOutlined, CalendarOutlined } from "@ant-design/icons";
import { getSummary } from "@/api/summaries";
import YoutubePlayer from "@/components/YoutubePlayer";
import OverallSummary from "@/components/OverallSummary";
import ReportSummary from "@/components/ReportSummary";
import SceneList from "@/components/SceneList";
import StatusBadge from "@/components/StatusBadge";
import type { SummaryDetailResponse } from "@/types";

function formatDuration(seconds: number): string {
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = seconds % 60;
  if (h > 0) return `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  return `${m}:${String(s).padStart(2, "0")}`;
}

export default function SummaryPage() {
  const { id } = useParams<{ id: string }>();

  const { data, isLoading } = useQuery<SummaryDetailResponse>({
    queryKey: ["summary", Number(id)],
    queryFn: () => getSummary(Number(id)).then((r) => r.data),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      if (status === "completed" || status === "failed") return false;
      return 2000;
    },
    enabled: !!id,
  });

  if (isLoading || !data) {
    return (
      <div style={{ display: "flex", justifyContent: "center", alignItems: "center", height: "100vh" }}>
        <Spin size="large" />
      </div>
    );
  }

  return (
    <div style={{ maxWidth: 800, margin: "0 auto", padding: "16px" }}>
      <div style={{ marginBottom: 16 }}>
        <Link to="/">
          <Button icon={<ArrowLeftOutlined />} type="text">
            홈으로
          </Button>
        </Link>
      </div>

      {/* 플레이어 — 상단 sticky */}
      {data.video && (
        <div
          style={{
            position: "sticky",
            top: 0,
            zIndex: 10,
            background: "#000",
            boxShadow: "0 2px 8px rgba(0,0,0,0.3)",
          }}
        >
          <YoutubePlayer videoId={data.video.video_id} />
        </div>
      )}

      <div style={{ display: "flex", alignItems: "center", gap: 8, marginTop: 16, marginBottom: 8 }}>
        <Typography.Title level={4} style={{ margin: 0, flex: 1 }}>
          {data.video?.title ?? "영상 제목 없음"}
        </Typography.Title>
        <StatusBadge status={data.status} />
      </div>

      <Space size={16} style={{ marginBottom: 16, flexWrap: "wrap" }}>
        {data.video?.channel && (
          <Typography.Text type="secondary">
            {data.video.channel}
          </Typography.Text>
        )}
        {data.video?.duration != null && (
          <Typography.Text type="secondary">
            <ClockCircleOutlined style={{ marginRight: 4 }} />
            {formatDuration(data.video.duration)}
          </Typography.Text>
        )}
        {data.video?.created_at && (
          <Typography.Text type="secondary">
            <CalendarOutlined style={{ marginRight: 4 }} />
            {new Date(data.video.created_at).toLocaleString("ko-KR", {
              year: "numeric", month: "2-digit", day: "2-digit",
              hour: "2-digit", minute: "2-digit",
            })} 등록
          </Typography.Text>
        )}
      </Space>

      {(data.status === "pending" || data.status === "processing") && (
        <div style={{ textAlign: "center", padding: "32px 0" }}>
          <Spin size="large" tip="AI가 요약 중입니다..." />
        </div>
      )}

      {data.status === "failed" && (
        <Alert
          type="error"
          message="요약 실패"
          description={data.error_message ?? "알 수 없는 오류가 발생했습니다."}
          showIcon
          style={{ marginBottom: 16 }}
        />
      )}

      {data.overall_summary && (
        <div style={{ marginBottom: 16 }}>
          <OverallSummary summary={data.overall_summary} />
        </div>
      )}

      {data.report_summary && (
        <div style={{ marginBottom: 16 }}>
          <ReportSummary report={data.report_summary} />
        </div>
      )}

      {data.scenes && data.scenes.length > 0 && (
        <SceneList scenes={data.scenes} storyboard={data.video?.storyboard} />
      )}
    </div>
  );
}
