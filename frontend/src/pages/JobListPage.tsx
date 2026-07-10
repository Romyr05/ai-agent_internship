import { useJobs } from "@/hooks/useJobs"
import { JobCard } from "@/components/JobCard"
import type { Job } from "@/lib/types"

export function JobListPage({
  onSelectJob,
}: {
  onSelectJob?: (jobId: string) => void
}) {
  const { data, isLoading, error } = useJobs()
  const jobs = (data ?? []) as Job[]

  return (
    <div className="mx-auto max-w-3xl p-6">
      <h1 className="mb-6 text-2xl font-semibold">Content jobs</h1>

      {isLoading && <p className="text-muted-foreground">Loading jobs...</p>}
      {error && (
        <p className="text-destructive">
          Could not load jobs: {error.message}
        </p>
      )}
      {!isLoading && !error && jobs.length === 0 && (
        <p className="text-muted-foreground">
          No jobs yet. Run the agent to create one.
        </p>
      )}

      <div className="grid gap-4">
        {jobs.map((job) => (
          <JobCard key={job.job_id} job={job} onSelect={onSelectJob} />
        ))}
      </div>
    </div>
  )
}
