import { useState } from "react"
import { useJobs } from "@/hooks/useJobs"
import { batchKey, groupJobsIntoBatches, type Batch } from "@/lib/batches"
import { StatusBadge } from "@/components/StatusBadge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { STATUS_LABELS, type Job, type JobStatus } from "@/lib/types"

const STATUSES: JobStatus[] = [
  "pending",
  "approved",
  "rejected",
  "posted",
  "failed",
  "expired",
  "superseded",
]

export function HistoryPage({
  onBack,
  onSelectBatch,
}: {
  onBack?: () => void
  onSelectBatch?: (batch: Batch) => void
}) {
  const [status, setStatus] = useState<string>("")
  // Fetch everything and group client-side: a server-side status filter
  // would amputate groups whose platforms diverged (FB posted, LI rejected).
  const { data, isLoading, error } = useJobs({})
  const batches = groupJobsIntoBatches((data ?? []) as Job[])
  // A group matches the filter if ANY of its jobs has that status.
  const visible = status
    ? batches.filter((b) => b.jobs.some((j) => j.status === status))
    : batches

  return (
    <div className="mx-auto max-w-3xl p-6">
      <Button variant="ghost" onClick={onBack} className="mb-4 -ml-2">
        ← Back
      </Button>

      <div className="mb-6 flex items-center justify-between">
        <h1 className="text-2xl font-semibold">History</h1>
        <select
          className="h-9 rounded-md border bg-transparent px-2 text-sm"
          value={status}
          onChange={(e) => setStatus(e.target.value)}
        >
          <option value="">All statuses</option>
          {STATUSES.map((s) => (
            <option key={s} value={s}>
              {STATUS_LABELS[s]}
            </option>
          ))}
        </select>
      </div>

      {isLoading && <p className="text-muted-foreground">Loading history...</p>}
      {error && (
        <p className="text-destructive">
          Could not load history: {error.message}
        </p>
      )}
      {!isLoading && !error && visible.length === 0 && (
        <p className="text-muted-foreground">No submissions match this filter.</p>
      )}

      <div className="grid gap-4">
        {visible.map((batch) => (
          <Card
            key={batchKey(batch)}
            className="cursor-pointer transition-colors hover:bg-accent"
            onClick={() => onSelectBatch?.(batch)}
          >
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle className="text-base">{batch.name}</CardTitle>
              <StatusBadge status={batch.rollup} />
            </CardHeader>
            <CardContent>
              <p className="text-sm text-muted-foreground">
                {batch.platforms.join(" · ")}
              </p>
              <p className="mt-2 text-xs text-muted-foreground">
                {new Date(batch.createdAt).toLocaleString()}
              </p>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  )
}
