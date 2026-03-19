import { useState } from "react";
import { Input, Button, Alert } from "antd";
import { SearchOutlined } from "@ant-design/icons";

interface Props {
  onSubmit: (url: string) => void;
  loading?: boolean;
  error?: string | null;
}

export default function UrlInput({ onSubmit, loading, error }: Props) {
  const [url, setUrl] = useState("");

  const handleSubmit = () => {
    const trimmed = url.trim();
    if (trimmed) onSubmit(trimmed);
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      <Input.Search
        size="large"
        placeholder="YouTube URL을 입력하세요 (예: https://www.youtube.com/watch?v=...)"
        enterButton={
          <Button type="primary" icon={<SearchOutlined />} loading={loading}>
            요약 시작
          </Button>
        }
        value={url}
        onChange={(e) => setUrl(e.target.value)}
        onSearch={handleSubmit}
        disabled={loading}
      />
      {error && <Alert type="error" message={error} showIcon />}
    </div>
  );
}
