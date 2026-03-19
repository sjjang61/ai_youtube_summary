import { Tag } from "antd";
import type { SummaryStatus } from "@/types";

const STATUS_CONFIG: Record<SummaryStatus, { color: string; label: string }> = {
  pending: { color: "default", label: "대기 중" },
  processing: { color: "processing", label: "분석 중" },
  completed: { color: "success", label: "완료" },
  failed: { color: "error", label: "실패" },
};

interface Props {
  status: SummaryStatus;
}

export default function StatusBadge({ status }: Props) {
  const { color, label } = STATUS_CONFIG[status] ?? { color: "default", label: status };
  return <Tag color={color}>{label}</Tag>;
}
