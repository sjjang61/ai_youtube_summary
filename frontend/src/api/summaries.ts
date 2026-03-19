import axios from "axios";
import type {
  SummaryCreateResponse,
  SummaryDetailResponse,
  SummaryListResponse,
} from "@/types";

const api = axios.create({ baseURL: "/api/v1" });

export const createSummary = (url: string) =>
  api.post<SummaryCreateResponse>("/summaries", { url });

export const getSummary = (id: number) =>
  api.get<SummaryDetailResponse>(`/summaries/${id}`);

export const listSummaries = (page = 1, size = 20, q = "") =>
  api.get<SummaryListResponse>("/summaries", { params: { page, size, q } });
