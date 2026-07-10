import { useJobHistory } from "@/hooks/useJobHistory"
import { StatusBadge } from "@/components/StatusBadge"

export function HistoryTimeline({ jobId }: { jobId: string }) {
  const { data, isLoading, error } = useJobHistory(jobId)

  if (isLoading) return <p className="text-sm text-muted-foreground">Loading history...</p>
  if (error) return <p className="text-sm text-destructive">{error.message}</p>

  const history = data ?? []
  // A job with no ancestors is a lineage of one — nothing worth showing.
  if (history.length <= 1) return null

  return (
    <div>
      <h2 className="mb-3 text-sm font-medium text-muted-foreground">History</h2>
      <ol className="space-y-3 border-l pl-4">
        {history.map((job) => {
          const isCurrent = job.job_id === jobId
          return (
            <li key={job.job_id} className="relative">
              <span
                className="absolute -left-[1.3rem] top-1.5 h-2 w-2 rounded-full bg-border"
                aria-hidden
              />
              <div className="flex items-center gap-2">
                <StatusBadge status={job.status} />
                <span className="text-sm">{job.platform}</span>
                {isCurrent && (
                  <span className="text-xs text-muted-foreground">(viewing)</span>
                )}
              </div>
              <p className="mt-1 line-clamp-2 text-xs text-muted-foreground">
                {job.caption}
              </p>
            </li>
          )
        })}
      </ol>
    </div>
  )
}
