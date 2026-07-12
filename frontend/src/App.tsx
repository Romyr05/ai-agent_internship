import { useState } from "react"
import type { Job } from "./lib/types"
import { useSession } from "./hooks/useSession"
import { JobListPage } from "./pages/JobListPage"
import { JobDetailPage } from "./pages/JobDetailPage"
import { EditorView } from "./pages/EditorView"
import { LoginPage } from "./pages/LoginPage"

type View =
  | { name: "list" }
  | { name: "detail"; jobId: string }
  | { name: "editor"; parentJob?: Job }

export default function App() {
  const { session, loading } = useSession()
  const [view, setView] = useState<View>({ name: "list" })

  if (loading) return null
  if (!session) return <LoginPage />

  if (view.name === "editor") {
    return (
      <EditorView
        userId={session.user.id}
        parentJob={view.parentJob}
        onBack={() => setView({ name: "list" })}
      />
    )
  }
  if (view.name === "detail") {
    return (
      <JobDetailPage
        jobId={view.jobId}
        onBack={() => setView({ name: "list" })}
        onRevise={(job) => setView({ name: "editor", parentJob: job })}
      />
    )
  }
  return (
    <JobListPage
      onSelectJob={(jobId) => setView({ name: "detail", jobId })}
      onNewDraft={() => setView({ name: "editor" })}
    />
  )
}
