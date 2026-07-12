import { useState } from "react"
import { useJobs } from "@/hooks/useJobs"
import { JobCard } from "@/components/JobCard"
import { Button } from "@/components/ui/button"
import type { Job, JobStatus } from "@/lib/types"

const STATUSES: JobStatus[] = [
  "pending",
  "approved",
  "rejected",
  "posted",
  "failed",
  "expired",
  "superseded",
]

export function JobListPage({
  onSelectJob,
  onNewDraft,
}: {
  onSelectJob?: (jobId: string) => void
  onNewDraft?: () => void
}) {
  const [status, setStatus] = useState<string>("")
  const { data, isLoading, error } = useJobs(status ? { status } : {})
  const jobs = (data ?? []) as Job[]

  return (
    <div className="mx-auto max-w-3xl p-6">
      <div className="mb-6 flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Content jobs</h1>
        <div className="flex items-center gap-2">
          <select
            className="h-9 rounded-md border bg-transparent px-2 text-sm"
            value={status}
            onChange={(e) => setStatus(e.target.value)}
          >
            <option value="">All statuses</option>
            {STATUSES.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
          <Button onClick={onNewDraft}>New draft</Button>
        </div>
      </div>

      {isLoading && <p className="text-muted-foreground">Loading jobs...</p>}
      {error && (
        <p className="text-destructive">
          Could not load jobs: {error.message}
        </p>
      )}
      {!isLoading && !error && jobs.length === 0 && (
        <p className="text-muted-foreground">No jobs match this filter.</p>
      )}

      <div className="grid gap-4">
        {jobs.map((job) => (
          <JobCard key={job.job_id} job={job} onSelect={onSelectJob} />
        ))}
      </div>
    </div>
  )
}
