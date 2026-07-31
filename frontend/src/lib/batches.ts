import type { Job, JobStatus } from "./types"

// One submission (= one /submit call = one n8n fan-out) as displayed in
// History. Grouping is client-side: rows share a batch_id stamped by the
// backend; legacy pre-migration rows have none and stand alone.
export interface Batch {
  batchId: string | null // null = legacy pre-migration job
  name: string // "marketing_3", or "Facebook — 7/2/2026" for legacy
  jobs: Job[]
  platforms: string[]
  createdAt: string // newest job in the group (sort key)
  rollup: JobStatus
}

// Most actionable state wins the group badge (planning.md §3.6).
const ROLLUP_ORDER: JobStatus[] = [
  "rejected",
  "pending",
  "failed",
  "expired",
  "approved",
  "posted",
  "superseded",
]

export function rollupStatus(jobs: Job[]): JobStatus {
  return ROLLUP_ORDER.find((s) => jobs.some((j) => j.status === s)) ?? "pending"
}

// Stable identifier for navigation: the batch_id, or the lone job's id for
// legacy groups.
export function batchKey(batch: Batch): string {
  return batch.batchId ?? batch.jobs[0].job_id
}

export function groupJobsIntoBatches(jobs: Job[]): Batch[] {
  const byBatch = new Map<string, Job[]>()
  for (const job of jobs) {
    // Legacy rows (no batch_id) each become their own single-item group.
    const key = job.batch_id ?? `legacy:${job.job_id}`
    byBatch.set(key, [...(byBatch.get(key) ?? []), job])
  }
  return [...byBatch.values()]
    .map((group) => ({
      batchId: group[0].batch_id,
      name:
        group[0].batch_name ??
        `${group[0].platform} — ${new Date(group[0].created_at).toLocaleDateString()}`,
      jobs: group,
      platforms: group.map((j) => j.platform),
      createdAt: group.reduce(
        (max, j) => (j.created_at > max ? j.created_at : max),
        group[0].created_at
      ),
      rollup: rollupStatus(group),
    }))
    .sort((a, b) => b.createdAt.localeCompare(a.createdAt))
}

export function findBatch(batches: Batch[], key: string): Batch | undefined {
  return batches.find((b) => batchKey(b) === key)
}
