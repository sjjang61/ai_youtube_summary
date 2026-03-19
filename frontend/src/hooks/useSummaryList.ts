import { useQuery } from "@tanstack/react-query";
import { listSummaries } from "@/api/summaries";

export function useSummaryList(page = 1, size = 20, q = "") {
  return useQuery({
    queryKey: ["summaries", page, size, q],
    queryFn: () => listSummaries(page, size, q).then((r) => r.data),
    staleTime: 30_000,
  });
}
