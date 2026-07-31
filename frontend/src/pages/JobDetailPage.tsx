import { useJob } from "@/hooks/useJob"
import { StatusBadge } from "@/components/StatusBadge"
import { HistoryTimeline } from "@/components/HistoryTimeline"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import type { Job, JobStatus } from "@/lib/types"

const TERMINAL_STATUSES: JobStatus[] = [
  "posted",
  "failed",
  "expired",
  "superseded",
]

const TERMINAL_MESSAGES: Record<string, string> = {
  posted: "This draft was approved and posted.",
  failed: "This draft failed to post.",
  expired: "This draft's approval request expired.",
  superseded: "Superseded — a newer draft was created and sent for approval.",
}

export function JobDetailPage({
  jobId,
  onBack,
  onRevise,
}: {
  jobId: string
  onBack?: () => void
  onRevise?: (job: Job) => void
}) {
  const { data: job, isLoading, error } = useJob(jobId)

  return (
    <div className="mx-auto max-w-3xl p-6">
      <Button variant="ghost" onClick={onBack} className="mb-4 -ml-2">
        ← Back
      </Button>

      {isLoading && <p className="text-muted-foreground">Loading job...</p>}
      {error && <p className="text-destructive">{error.message}</p>}

      {job && (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <h1 className="text-2xl font-semibold">
              {job.platform}
              {job.topic ? ` — ${job.topic}` : ""}
            </h1>
            <StatusBadge status={job.status} />
          </div>

          {job.image_urls.length > 0 && (
            <div className="flex flex-wrap gap-3">
              {job.image_urls.map((url) => (
                <img
                  key={url}
                  src={url}
                  alt=""
                  className="h-40 w-40 rounded-md border object-cover"
                />
              ))}
            </div>
          )}

          <Card>
            <CardContent className="whitespace-pre-wrap pt-6 text-sm">
              {job.caption}
            </CardContent>
          </Card>

          {job.feedback && (
            <div>
              <h2 className="mb-1 text-sm font-medium text-muted-foreground">
                Feedback
              </h2>
              <p className="text-sm">{job.feedback}</p>
            </div>
          )}

          {TERMINAL_STATUSES.includes(job.status) && (
            <div className="rounded-md border bg-muted px-4 py-3 text-sm text-muted-foreground">
              {TERMINAL_MESSAGES[job.status]}
            </div>
          )}

          {/* Actionable queue is `rejected` only — revision happens in the
              editor, which loads caption_without_utm + image_urls from this
              job (revisions start with a fresh refinement history); the button
              disappears once polling flips the job to `superseded` after a
              successful resubmit. */}
          {job.status === "rejected" && (
            <Button onClick={() => onRevise?.(job)}>Revise in editor</Button>
          )}

          <HistoryTimeline jobId={jobId} />
        </div>
      )}
    </div>
  )
}
