// Shape of one job as served by GET /jobs and GET /jobs/{id}
// (backend schemas/jobs.py JobOut)
export type JobStatus =
  | "pending"
  | "approved"
  | "rejected"
  | "posted"
  | "failed"
  | "expired"
  | "superseded"

// Display names only — API/DB keep the raw status values (a filter still
// sends ?status=pending).
export const STATUS_LABELS: Record<JobStatus, string> = {
  pending: "waiting for approval",
  approved: "approved",
  rejected: "rejected",
  posted: "posted",
  failed: "failed",
  expired: "expired",
  superseded: "superseded",
}

export interface RefinementTurn {
  prompt: string
  response: string
}

export interface Job {
  job_id: string
  parent_job_id: string | null
  platform: string
  topic: string | null
  caption: string
  caption_without_utm: string
  utm_link: string | null
  image_urls: string[]
  status: JobStatus
  feedback: string | null
  campaign: string
  created_at: string
  updated_at: string
  publish_at: string | null
  batch_id: string | null
  batch_name: string | null
  with_link: boolean
}
