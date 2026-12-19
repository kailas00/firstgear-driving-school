"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ApiError, apiFetch } from "@/lib/api";
import type {
  Activity,
  ActivityKind,
  CreateEnquiryPayload,
  CrmSummary,
  DutyStatus,
  Enquiry,
  EnquiryDetail,
  EnquiryStatus,
  FollowUp,
  LostReason,
  MyTrial,
  PaginatedResponse,
  TrialRequest,
  TrialSlot,
  TrialVerdict,
  TrialWindow,
} from "@/lib/types";

export type InboxTab = "waiting" | "mine" | "overdue" | "all";

export function useEnquiries(tab: InboxTab = "all") {
  return useQuery<PaginatedResponse<Enquiry>, ApiError>({
    queryKey: ["enquiries", tab],
    queryFn: () =>
      apiFetch<PaginatedResponse<Enquiry>>(`/api/enquiries?tab=${tab}`),
  });
}

export function useEnquiry(id: string) {
  return useQuery<EnquiryDetail, ApiError>({
    queryKey: ["enquiry", id],
    queryFn: () => apiFetch<EnquiryDetail>(`/api/enquiries/${id}`),
    enabled: Boolean(id),
  });
}

export function useCreateEnquiry() {
  const qc = useQueryClient();
  return useMutation<Enquiry, ApiError, CreateEnquiryPayload>({
    mutationFn: (payload) =>
      apiFetch<Enquiry>("/api/enquiries", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["enquiries"] });
    },
  });
}

export function useUpdateEnquiry(id: string) {
  const qc = useQueryClient();
  return useMutation<Enquiry, ApiError, Partial<CreateEnquiryPayload>>({
    mutationFn: (payload) =>
      apiFetch<Enquiry>(`/api/enquiries/${id}`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["enquiry", id] });
      qc.invalidateQueries({ queryKey: ["enquiries"] });
    },
  });
}

export function useLogActivity(id: string) {
  const qc = useQueryClient();
  return useMutation<
    Activity,
    ApiError,
    { kind: ActivityKind; summary: string }
  >({
    mutationFn: (payload) =>
      apiFetch<Activity>(`/api/enquiries/${id}/activities`, {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["enquiry", id] });
      qc.invalidateQueries({ queryKey: ["enquiries"] });
    },
  });
}

export function useClaim() {
  const qc = useQueryClient();
  return useMutation<Enquiry, ApiError, string>({
    mutationFn: (enquiryId) =>
      apiFetch<Enquiry>(`/api/enquiries/${enquiryId}/claim`, {
        method: "POST",
      }),
    onSuccess: (_data, enquiryId) => {
      qc.invalidateQueries({ queryKey: ["enquiry", enquiryId] });
      qc.invalidateQueries({ queryKey: ["enquiries"] });
    },
  });
}

export function useReassign(id: string) {
  const qc = useQueryClient();
  return useMutation<Enquiry, ApiError, string>({
    mutationFn: (userId) =>
      apiFetch<Enquiry>(`/api/enquiries/${id}/reassign`, {
        method: "POST",
        body: JSON.stringify({ user_id: userId }),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["enquiry", id] });
      qc.invalidateQueries({ queryKey: ["enquiries"] });
    },
  });
}

export function useSetStatus(id: string) {
  const qc = useQueryClient();
  return useMutation<
    Enquiry,
    ApiError,
    { status: EnquiryStatus; lost_reason?: LostReason | ""; lost_note?: string }
  >({
    mutationFn: (payload) =>
      apiFetch<Enquiry>(`/api/enquiries/${id}/status`, {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["enquiry", id] });
      qc.invalidateQueries({ queryKey: ["enquiries"] });
    },
  });
}

export function useFollowUps(params?: { mine?: boolean; due?: boolean }) {
  const sp = new URLSearchParams();
  if (params?.mine) sp.set("mine", "1");
  if (params?.due) sp.set("due", "1");
  const qs = sp.toString();
  return useQuery<PaginatedResponse<FollowUp>, ApiError>({
    queryKey: ["followups", qs],
    queryFn: () =>
      apiFetch<PaginatedResponse<FollowUp>>(
        `/api/crm/followups${qs ? `?${qs}` : ""}`
      ),
  });
}

export function useCreateFollowUp() {
  const qc = useQueryClient();
  return useMutation<
    FollowUp,
    ApiError,
    { enquiry: string; due_at: string; note: string }
  >({
    mutationFn: (payload) =>
      apiFetch<FollowUp>("/api/crm/followups", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: (_data, vars) => {
      qc.invalidateQueries({ queryKey: ["followups"] });
      qc.invalidateQueries({ queryKey: ["enquiry", vars.enquiry] });
    },
  });
}

export function useMarkFollowUpDone() {
  const qc = useQueryClient();
  return useMutation<FollowUp, ApiError, string>({
    mutationFn: (id) =>
      apiFetch<FollowUp>(`/api/crm/followups/${id}/done`, { method: "POST" }),
    onSuccess: (data) => {
      qc.invalidateQueries({ queryKey: ["followups"] });
      qc.invalidateQueries({ queryKey: ["enquiry", data.enquiry] });
    },
  });
}

export function useDuty() {
  return useQuery<DutyStatus, ApiError>({
    queryKey: ["crm-duty"],
    queryFn: () => apiFetch<DutyStatus>("/api/crm/duty"),
  });
}

export function useToggleDuty() {
  const qc = useQueryClient();
  return useMutation<DutyStatus, ApiError, { on: boolean; user_id?: string }>({
    mutationFn: (payload) =>
      apiFetch<DutyStatus>("/api/crm/duty", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["crm-duty"] });
    },
  });
}

export function useTrialRequests(statusFilter?: string) {
  const qs = statusFilter ? `?status=${encodeURIComponent(statusFilter)}` : "";
  return useQuery<PaginatedResponse<TrialRequest>, ApiError>({
    queryKey: ["trial-requests", statusFilter ?? "all"],
    queryFn: () =>
      apiFetch<PaginatedResponse<TrialRequest>>(`/api/crm/trial-requests${qs}`),
  });
}

export function useRequestTrial(enquiryId: string) {
  const qc = useQueryClient();
  return useMutation<TrialRequest, ApiError, { window_id: string; date: string }>(
    {
      mutationFn: (payload) =>
        apiFetch<TrialRequest>(`/api/enquiries/${enquiryId}/trial-request`, {
          method: "POST",
          body: JSON.stringify(payload),
        }),
      onSuccess: () => {
        qc.invalidateQueries({ queryKey: ["enquiry", enquiryId] });
        qc.invalidateQueries({ queryKey: ["enquiries"] });
        qc.invalidateQueries({ queryKey: ["trial-requests"] });
      },
    }
  );
}

export function useConfirmTrial() {
  const qc = useQueryClient();
  return useMutation<
    { trial_request: TrialRequest; lesson_id: string },
    ApiError,
    { requestId: string; instructor_id: string; vehicle_id: string }
  >({
    mutationFn: ({ requestId, instructor_id, vehicle_id }) =>
      apiFetch(`/api/crm/trial-requests/${requestId}/confirm`, {
        method: "POST",
        body: JSON.stringify({ instructor_id, vehicle_id }),
      }),
    onSuccess: (data) => {
      qc.invalidateQueries({ queryKey: ["trial-requests"] });
      qc.invalidateQueries({ queryKey: ["enquiry", data.trial_request.enquiry] });
      qc.invalidateQueries({ queryKey: ["enquiries"] });
    },
  });
}

export function useDeclineTrial() {
  const qc = useQueryClient();
  return useMutation<
    TrialRequest,
    ApiError,
    { requestId: string; reason: string }
  >({
    mutationFn: ({ requestId, reason }) =>
      apiFetch<TrialRequest>(`/api/crm/trial-requests/${requestId}/decline`, {
        method: "POST",
        body: JSON.stringify({ reason }),
      }),
    onSuccess: (data) => {
      qc.invalidateQueries({ queryKey: ["trial-requests"] });
      qc.invalidateQueries({ queryKey: ["enquiry", data.enquiry] });
    },
  });
}

export function useBookTrial(enquiryId: string) {
  const qc = useQueryClient();
  return useMutation<
    { lesson_id: string; start: string; end: string },
    ApiError,
    { window_id: string; date: string; instructor_id: string; vehicle_id: string }
  >({
    mutationFn: (payload) =>
      apiFetch(`/api/enquiries/${enquiryId}/book-trial`, {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["enquiry", enquiryId] });
      qc.invalidateQueries({ queryKey: ["enquiries"] });
      qc.invalidateQueries({ queryKey: ["trial-requests"] });
    },
  });
}

export function useMyTrials() {
  return useQuery<MyTrial[], ApiError>({
    queryKey: ["my-trials"],
    queryFn: () => apiFetch<MyTrial[]>("/api/crm/my-trials"),
  });
}

export function useMarkTrialDone() {
  const qc = useQueryClient();
  return useMutation<
    MyTrial,
    ApiError,
    { lessonId: string; verdict: TrialVerdict; note: string }
  >({
    mutationFn: ({ lessonId, verdict, note }) =>
      apiFetch<MyTrial>(`/api/crm/my-trials/${lessonId}/done`, {
        method: "POST",
        body: JSON.stringify({ verdict, note }),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["my-trials"] });
      qc.invalidateQueries({ queryKey: ["enquiries"] });
    },
  });
}

export function useConvert(enquiryId: string) {
  const qc = useQueryClient();
  return useMutation<{ learner_id: string }, ApiError, void>({
    mutationFn: () =>
      apiFetch<{ learner_id: string }>(`/api/enquiries/${enquiryId}/convert`, {
        method: "POST",
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["enquiry", enquiryId] });
      qc.invalidateQueries({ queryKey: ["enquiries"] });
      qc.invalidateQueries({ queryKey: ["learners"] });
    },
  });
}

export function useCrmSummary(start: string, end: string) {
  return useQuery<CrmSummary, ApiError>({
    queryKey: ["crm-summary", start, end],
    queryFn: () =>
      apiFetch<CrmSummary>(
        `/api/crm/reports/summary?start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}`
      ),
  });
}

export function useTrialWindows() {
  return useQuery<PaginatedResponse<TrialWindow>, ApiError>({
    queryKey: ["trial-windows"],
    queryFn: () => apiFetch<PaginatedResponse<TrialWindow>>("/api/crm/trial-windows"),
  });
}

export function usePublicTrialSlots(vehicleType: "CAR" | "SCOOTER") {
  return useQuery<TrialSlot[], ApiError>({
    queryKey: ["public-trial-slots", vehicleType],
    queryFn: () =>
      apiFetch<TrialSlot[]>(
        `/api/crm/public/trial-slots?vehicle_type=${vehicleType}`
      ),
  });
}

export function useCreateTrialWindow() {
  const qc = useQueryClient();
  return useMutation<
    TrialWindow,
    ApiError,
    Omit<TrialWindow, "id" | "created_at">
  >({
    mutationFn: (payload) =>
      apiFetch<TrialWindow>("/api/crm/trial-windows", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["trial-windows"] });
      qc.invalidateQueries({ queryKey: ["public-trial-slots"] });
    },
  });
}

export function useUpdateTrialWindow() {
  const qc = useQueryClient();
  return useMutation<
    TrialWindow,
    ApiError,
    { id: string; payload: Partial<Omit<TrialWindow, "id" | "created_at">> }
  >({
    mutationFn: ({ id, payload }) =>
      apiFetch<TrialWindow>(`/api/crm/trial-windows/${id}`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["trial-windows"] });
      qc.invalidateQueries({ queryKey: ["public-trial-slots"] });
    },
  });
}

export function useDeleteTrialWindow() {
  const qc = useQueryClient();
  return useMutation<void, ApiError, string>({
    mutationFn: (id) =>
      apiFetch<void>(`/api/crm/trial-windows/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["trial-windows"] });
      qc.invalidateQueries({ queryKey: ["public-trial-slots"] });
    },
  });
}
