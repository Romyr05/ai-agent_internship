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
  refinement_history: RefinementTurn[] | null
  campaign: string
  created_at: string
  updated_at: string
}
