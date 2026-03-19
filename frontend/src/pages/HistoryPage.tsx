import { useState } from "react";
import { Link } from "react-router-dom";
import { Typography, Input, Pagination, Spin, Empty, Button } from "antd";
import { ArrowLeftOutlined, SearchOutlined } from "@ant-design/icons";
import SummaryCard from "@/components/SummaryCard";
import { useSummaryList } from "@/hooks/useSummaryList";

export default function HistoryPage() {
  const [page, setPage] = useState(1);
  const [searchInput, setSearchInput] = useState("");
  const [q, setQ] = useState("");

  const { data, isLoading } = useSummaryList(page, 20, q);

  const handleSearch = (value: string) => {
    setQ(value);
    setPage(1);
  };

  return (
    <div style={{ maxWidth: 800, margin: "0 auto", padding: "16px" }}>
      <div style={{ marginBottom: 16 }}>
        <Link to="/">
          <Button icon={<ArrowLeftOutlined />} type="text">
            홈으로
          </Button>
        </Link>
      </div>

      <Typography.Title level={3} style={{ marginBottom: 16 }}>
        요약 이력
      </Typography.Title>

      <Input.Search
        placeholder="영상 제목 또는 채널명으로 검색"
        enterButton={<SearchOutlined />}
        size="middle"
        value={searchInput}
        onChange={(e) => setSearchInput(e.target.value)}
        onSearch={handleSearch}
        style={{ marginBottom: 24 }}
        allowClear
      />

      {isLoading ? (
        <div style={{ textAlign: "center", padding: "40px 0" }}>
          <Spin size="large" />
        </div>
      ) : data?.items.length === 0 ? (
        <Empty description="요약 이력이 없습니다." />
      ) : (
        <>
          <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            {data?.items.map((item) => (
              <SummaryCard key={item.summary_id} item={item} />
            ))}
          </div>

          {data && data.total > 20 && (
            <div style={{ textAlign: "center", marginTop: 24 }}>
              <Pagination
                current={page}
                total={data.total}
                pageSize={20}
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
