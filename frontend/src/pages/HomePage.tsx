import { useEffect } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Typography, Alert, Divider, Progress, Space, Button } from "antd";
import { CloseCircleOutlined, HistoryOutlined, YoutubeOutlined } from "@ant-design/icons";
import UrlInput from "@/components/UrlInput";
import SummaryCard from "@/components/SummaryCard";
import { useSummaryCreate } from "@/hooks/useSummaryCreate";
import { useSummaryList } from "@/hooks/useSummaryList";

function getProgressLabel(status: string | undefined, progress: number): string {
  if (status === "completed") return "요약 완료!";
  if (status === "failed") return "요약 실패";
  if (status === "processing") {
    if (progress < 50) return "Claude AI가 자막을 분석하고 있습니다...";
    if (progress < 80) return "구간별 요약을 생성하고 있습니다...";
    return "요약 결과를 정리하고 있습니다...";
  }
  return "YouTube 자막을 수집하고 있습니다...";
}

function getEstimatedTime(status: string | undefined): string {
  if (status === "processing") return "영상 길이에 따라 약 30초 ~ 2분 소요됩니다";
  return "잠시 후 분석이 시작됩니다";
}

export default function HomePage() {
  const navigate = useNavigate();
  const { mutation, summaryDetail, summaryId, isPending, progress, cancel } = useSummaryCreate();
  const { data: listData } = useSummaryList(1, 6);

  const handleSubmit = (url: string) => {
    mutation.mutate(url, {
      onSuccess: (data) => {
        // 이미 완료된 요약이면 바로 이동
        if (data.status === "completed") {
          navigate(`/summary/${data.summary_id}`);
        }
      },
    });
  };

  // 폴링 완료 시 상세 페이지로 이동 (useEffect로 렌더 사이드이펙트 방지)
  useEffect(() => {
    if (summaryDetail?.status === "completed" && summaryId) {
      navigate(`/summary/${summaryId}`);
    }
  }, [summaryDetail?.status, summaryId, navigate]);

  const errorMsg =
    mutation.error instanceof Error ? mutation.error.message : null;

  const status = summaryDetail?.status;

  return (
    <div style={{ maxWidth: 800, margin: "0 auto", padding: "40px 16px" }}>
      <div style={{ display: "flex", justifyContent: "flex-end", gap: 8, marginBottom: 16 }}>
        <Link to="/history">
          <Button icon={<HistoryOutlined />} type="text">요약 이력</Button>
        </Link>
        <Link to="/channels">
          <Button icon={<YoutubeOutlined />} type="text">채널 관리</Button>
        </Link>
      </div>

      <Typography.Title level={2} style={{ textAlign: "center", marginBottom: 8 }}>
        YouTube 영상 요약
      </Typography.Title>
      <Typography.Paragraph type="secondary" style={{ textAlign: "center", marginBottom: 32 }}>
        YouTube URL을 입력하면 AI가 전체 요약과 장면별 요약을 제공합니다.
      </Typography.Paragraph>

      <UrlInput onSubmit={handleSubmit} loading={isPending} error={errorMsg} />

      {isPending && (
        <div style={{ marginTop: 32 }}>
          <Progress
            percent={Math.round(progress)}
            status="active"
            strokeColor={{ from: "#108ee9", to: "#87d068" }}
            style={{ marginBottom: 8 }}
          />
          <Space direction="vertical" size={2} style={{ width: "100%", textAlign: "center" }}>
            <Typography.Text strong>
              {getProgressLabel(status, progress)}
            </Typography.Text>
            <Typography.Text type="secondary" style={{ fontSize: 12 }}>
              {getEstimatedTime(status)}
            </Typography.Text>
            <Button
              icon={<CloseCircleOutlined />}
              size="small"
              danger
              type="text"
              onClick={cancel}
              style={{ marginTop: 8 }}
            >
              취소
            </Button>
          </Space>
        </div>
      )}

      {summaryDetail?.status === "failed" && (
        <Alert
          type="error"
          message="요약 실패"
          description={summaryDetail.error_message ?? "알 수 없는 오류가 발생했습니다."}
          style={{ marginTop: 16 }}
          showIcon
        />
      )}

      {listData && listData.items.length > 0 && (
        <div style={{ marginTop: 48 }}>
          <Divider />
          <Typography.Title level={4}>최근 요약</Typography.Title>
          <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            {listData.items.map((item) => (
              <SummaryCard key={item.summary_id} item={item} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
