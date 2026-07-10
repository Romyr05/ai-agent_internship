// Shape of one job as served by GET /jobs and GET /jobs/{id}
// (backend serialize_job in backend/main.py)
export type JobStatus =
  | "pending"
  | "approved"
  | "rejected"
  | "posted"
  | "failed"
  | "expired"
  | "superseded"

export interface Job {
  job_id: string
  parent_job_id: string | null
  platform: string
  topic: string
  caption: string
  caption_without_utm: string
  utm_link: string | null
  image_urls: string[]
  status: JobStatus
  feedback: string | null
  campaign: string
  created_at: string
  updated_at: string
}
