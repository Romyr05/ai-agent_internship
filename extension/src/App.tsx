import { useState } from "react"
import type { Job } from "./lib/types"
import { batchKey } from "./lib/batches"
import { useSession } from "./hooks/useSession"
import { HistoryPage } from "./pages/HistoryPage"
import { BatchDetailPage } from "./pages/BatchDetailPage"
import { JobDetailPage } from "./pages/JobDetailPage"
import { EditorView } from "./pages/EditorView"
import { LoginPage } from "./pages/LoginPage"

// The editor is the home page; History sits behind its top-right button.
// editor ⇄ history → batch (marketing_N) → job detail → Revise → editor.
type View =
  | { name: "editor"; parentJob?: Job }
  | { name: "history" }
  | { name: "batch"; batchKey: string }
  | { name: "detail"; jobId: string; fromBatchKey?: string }

export default function App() {
  const { session, loading } = useSession()
  const [view, setView] = useState<View>({ name: "editor" })

  if (loading) return null
  if (!session) return <LoginPage />

  if (view.name === "history") {
    return (
      <HistoryPage
        onBack={() => setView({ name: "editor" })}
        onSelectBatch={(batch) =>
          setView({ name: "batch", batchKey: batchKey(batch) })
        }
      />
    )
  }
  if (view.name === "batch") {
    return (
      <BatchDetailPage
        batchKey={view.batchKey}
        onBack={() => setView({ name: "history" })}
        onSelectJob={(jobId) =>
          setView({ name: "detail", jobId, fromBatchKey: view.batchKey })
        }
      />
    )
  }
  if (view.name === "detail") {
    const fromBatchKey = view.fromBatchKey
    return (
      <JobDetailPage
        jobId={view.jobId}
        onBack={() =>
          setView(
            fromBatchKey
              ? { name: "batch", batchKey: fromBatchKey }
              : { name: "history" }
          )
        }
        onRevise={(job) => setView({ name: "editor", parentJob: job })}
      />
    )
  }
  return (
    <EditorView
      userId={session.user.id}
      parentJob={view.parentJob}
      onBack={() => setView({ name: "editor" })}
      onHistory={() => setView({ name: "history" })}
      // Landing on the fresh submission is the post-submit confirmation.
      onSubmitted={(batchId) =>
        setView(batchId ? { name: "batch", batchKey: batchId } : { name: "history" })
      }
    />
  )
}
