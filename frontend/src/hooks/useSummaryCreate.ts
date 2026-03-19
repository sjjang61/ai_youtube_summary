import { useState, useEffect, useRef } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createSummary, getSummary } from "@/api/summaries";
import type { SummaryDetailResponse } from "@/types";

export function useSummaryCreate() {
  const [summaryId, setSummaryId] = useState<number | null>(null);
  const [progress, setProgress] = useState(0);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const queryClient = useQueryClient();

  const mutation = useMutation({
    mutationFn: (url: string) => createSummary(url).then((r) => r.data),
    onSuccess: (data) => {
      setSummaryId(data.summary_id);
      setProgress(0);
    },
  });

  const { data: summaryDetail } = useQuery<SummaryDetailResponse>({
    queryKey: ["summary", summaryId],
    queryFn: () => getSummary(summaryId!).then((r) => r.data),
    enabled: !!summaryId,
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      if (status === "completed" || status === "failed") return false;
      return 2000;
    },
  });

  // 완료 시 목록 캐시 무효화 (useEffect로 렌더 사이드이펙트 방지)
  useEffect(() => {
    if (summaryDetail?.status === "completed") {
      queryClient.invalidateQueries({ queryKey: ["summaries"] });
    }
  }, [summaryDetail?.status, queryClient]);

  // progress bar 시뮬레이션
  useEffect(() => {
    const status = summaryDetail?.status;

    if (status === "completed") {
      setProgress(100);
      return;
    }

    if (status === "failed") {
      // 실패 시 progress 멈춤
      if (intervalRef.current) clearInterval(intervalRef.current);
      return;
    }

    if (!summaryId) {
      setProgress(0);
      return;
    }

    if (intervalRef.current) clearInterval(intervalRef.current);

    intervalRef.current = setInterval(() => {
      setProgress((prev) => {
        // summaryId 직후 첫 poll 응답 전(status=undefined)도 pending 처럼 처리
        if (status === "pending" || status === undefined) {
          return Math.min(prev + 2, 15);
        }
        if (status === "processing") {
          // 천천히 85%까지 (~60초 소요)
          return Math.min(prev + 0.4, 85);
        }
        return prev;
      });
    }, 500);

    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, [summaryDetail?.status, summaryId]);

  const cancel = () => {
    if (intervalRef.current) clearInterval(intervalRef.current);
    if (summaryId) {
      queryClient.removeQueries({ queryKey: ["summary", summaryId] });
    }
    setSummaryId(null);
    setProgress(0);
    mutation.reset();
  };

  const isPending =
    !!summaryId &&
    summaryDetail?.status !== "completed" &&
    summaryDetail?.status !== "failed";

  return { mutation, summaryDetail, summaryId, isPending, progress, cancel };
}
