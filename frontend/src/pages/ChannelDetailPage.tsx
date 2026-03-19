import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  Avatar,
  Button,
  Empty,
  Pagination,
  Select,
  Spin,
  Typography,
} from "antd";
import { ArrowLeftOutlined } from "@ant-design/icons";
import { useChannels, useChannelSummaries } from "@/hooks/useChannels";
import SummaryCard from "@/components/SummaryCard";

const PAGE_SIZE_OPTIONS = [10, 20, 30];

export default function ChannelDetailPage() {
  const { id } = useParams<{ id: string }>();
  const channelId = Number(id);

  const [page, setPage] = useState(1);
  const [size, setSize] = useState(20);

  const { data: channels, isLoading: channelsLoading } = useChannels();
  const channel = channels?.find((c) => c.id === channelId);

  const { data, isLoading } = useChannelSummaries(channelId, page, size);

  const handleSizeChange = (newSize: number) => {
    setSize(newSize);
    setPage(1);
  };

  return (
    <div style={{ maxWidth: 860, margin: "0 auto", padding: "16px" }}>
      {/* 뒤로가기 */}
      <div style={{ marginBottom: 16 }}>
        <Link to="/channels">
          <Button icon={<ArrowLeftOutlined />} type="text">
            채널 목록
          </Button>
        </Link>
      </div>

      {/* 채널 헤더 */}
      {channelsLoading ? (
        <Spin />
      ) : channel ? (
        <div style={{ display: "flex", alignItems: "center", gap: 16, marginBottom: 28 }}>
          {channel.thumbnail ? (
            <Avatar src={channel.thumbnail} size={64} />
          ) : (
            <Avatar size={64} style={{ fontSize: 24 }}>
              {channel.name?.[0] ?? "?"}
            </Avatar>
          )}
          <div>
            <Typography.Title level={3} style={{ margin: 0 }}>
              {channel.name ?? channel.channel_id}
            </Typography.Title>
            <Typography.Text type="secondary" style={{ fontSize: 13 }}>
              {channel.channel_id}
            </Typography.Text>
          </div>
        </div>
      ) : null}

      {/* 목록 헤더 (총 건수 + 페이지 크기 선택) */}
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: 16,
        }}
      >
        <Typography.Text type="secondary">
          {data ? `총 ${data.total}개의 요약` : ""}
        </Typography.Text>
        <Select
          value={size}
          onChange={handleSizeChange}
          options={PAGE_SIZE_OPTIONS.map((n) => ({ value: n, label: `${n}개씩 보기` }))}
          style={{ width: 130 }}
          size="small"
        />
      </div>

      {/* 요약 목록 */}
      {isLoading ? (
        <div style={{ textAlign: "center", padding: "48px 0" }}>
          <Spin size="large" />
        </div>
      ) : data?.items.length === 0 ? (
        <Empty description="분석된 영상이 없습니다." style={{ padding: "60px 0" }} />
      ) : (
        <>
          <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            {data?.items.map((item) => (
              <SummaryCard key={item.summary_id} item={item} />
            ))}
          </div>

          {data && data.total > size && (
            <div style={{ textAlign: "center", marginTop: 24 }}>
              <Pagination
                current={page}
                total={data.total}
                pageSize={size}
                onChange={setPage}
                showSizeChanger={false}
              />
            </div>
          )}
        </>
      )}
    </div>
  );
}
