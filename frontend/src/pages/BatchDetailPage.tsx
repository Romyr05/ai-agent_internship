import { useJobs } from "@/hooks/useJobs"
import { findBatch, groupJobsIntoBatches } from "@/lib/batches"
import { StatusBadge } from "@/components/StatusBadge"
import { JobCard } from "@/components/JobCard"
import { Button } from "@/components/ui/button"
import type { Job } from "@/lib/types"

export function BatchDetailPage({
  batchKey: selectedKey,
  onBack,
  onSelectJob,
}: {
  batchKey: string
  onBack?: () => void
  onSelectJob?: (jobId: string) => void
}) {
  // Re-derived from the jobs list (no dedicated endpoint): the group is a
  // display concept, the per-platform rows stay the source of truth.
  const { data, isLoading, error } = useJobs({})
  const batch = findBatch(groupJobsIntoBatches((data ?? []) as Job[]), selectedKey)
  const images = batch?.jobs[0]?.image_urls ?? []

  return (
    <div className="mx-auto max-w-3xl p-6">
      <Button variant="ghost" onClick={onBack} className="mb-4 -ml-2">
        ← Back to history
      </Button>

      {isLoading && <p className="text-muted-foreground">Loading submission...</p>}
      {error && <p className="text-destructive">{error.message}</p>}
      {!isLoading && !error && !batch && (
        <p className="text-muted-foreground">Submission not found.</p>
      )}

      {batch && (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <h1 className="text-2xl font-semibold">{batch.name}</h1>
            <StatusBadge status={batch.rollup} />
          </div>

          <p className="text-sm text-muted-foreground">
            Social Media: {batch.platforms.join(" and ")}
          </p>

          {/* Images shown once at group level — all platforms share them. */}
          {images.length > 0 && (
            <div className="flex flex-wrap gap-3">
              {images.map((url) => (
                <img
                  key={url}
                  src={url}
                  alt=""
                  className="h-40 w-40 rounded-md border object-cover"
                />
              ))}
            </div>
          )}

          {/* One labelled card per platform with its own status; clicking
              opens the job detail (feedback, timeline, Revise). */}
          <div className="grid gap-4">
            {batch.jobs.map((job) => (
              <JobCard
                key={job.job_id}
                job={job}
                title={job.platform}
                onSelect={onSelectJob}
              />
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
