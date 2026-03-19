import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { listChannels, createChannel, updateChannel, deleteChannel, runChannelNow, getChannelSummaries } from "@/api/channels";
import type { ChannelCreateRequest, ChannelUpdateRequest } from "@/types";

const QUERY_KEY = ["channels"];

export function useChannels() {
  return useQuery({
    queryKey: QUERY_KEY,
    queryFn: () => listChannels().then((r) => r.data),
    staleTime: 30_000,
  });
}

export function useCreateChannel() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: ChannelCreateRequest) => createChannel(data).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: QUERY_KEY }),
  });
}

export function useUpdateChannel() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: ChannelUpdateRequest }) =>
      updateChannel(id, data).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: QUERY_KEY }),
  });
}

export function useDeleteChannel() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => deleteChannel(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: QUERY_KEY }),
  });
}

export function useRunChannelNow() {
  return useMutation({
    mutationFn: (id: number) => runChannelNow(id).then((r) => r.data),
  });
}

export function useChannelSummaries(channelId: number, page: number, size: number) {
  return useQuery({
    queryKey: ["channel-summaries", channelId, page, size],
    queryFn: () => getChannelSummaries(channelId, page, size).then((r) => r.data),
    enabled: !!channelId,
    staleTime: 30_000,
  });
}
