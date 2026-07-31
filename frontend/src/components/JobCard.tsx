import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { StatusBadge } from "@/components/StatusBadge"
import type { Job } from "@/lib/types"

export function JobCard({
  job,
  onSelect,
  title,
}: {
  job: Job
  onSelect?: (jobId: string) => void
  title?: string
}) {
  return (
    <Card
      className="cursor-pointer transition-colors hover:bg-accent"
      onClick={() => onSelect?.(job.job_id)}
    >
      <CardHeader className="flex flex-row items-center justify-between">
        <CardTitle className="text-base">
          {title ?? `${job.platform}${job.topic ? ` — ${job.topic}` : ""}`}
        </CardTitle>
        <StatusBadge status={job.status} />
      </CardHeader>
      <CardContent>
        <p className="line-clamp-2 text-sm text-muted-foreground">
          {job.caption_without_utm}
        </p>
        <p className="mt-2 text-xs text-muted-foreground">
          {new Date(job.created_at).toLocaleString()}
        </p>
      </CardContent>
    </Card>
  )
}
