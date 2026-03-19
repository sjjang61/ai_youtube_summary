import axios from "axios";
import type { Channel, ChannelCreateRequest, ChannelUpdateRequest } from "@/types";

const api = axios.create({ baseURL: "/api/v1" });

export const listChannels = () =>
  api.get<Channel[]>("/channels");

export const createChannel = (data: ChannelCreateRequest) =>
  api.post<Channel>("/channels", data);

export const updateChannel = (id: number, data: ChannelUpdateRequest) =>
  api.patch<Channel>(`/channels/${id}`, data);

export const deleteChannel = (id: number) =>
  api.delete(`/channels/${id}`);

export const runChannelNow = (id: number) =>
  api.post<{ message: string }>(`/channels/${id}/run`);

export const getChannelSummaries = (id: number, page = 1, size = 20) =>
  api.get<import("@/types").SummaryListResponse>(`/channels/${id}/summaries`, {
    params: { page, size },
  });
