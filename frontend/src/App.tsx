import { useState } from "react"
import { useSession } from "./hooks/useSession"
import { JobListPage } from "./pages/JobListPage"
import { JobDetailPage } from "./pages/JobDetailPage"
import { LoginPage } from "./pages/LoginPage"

export default function App() {
  const { session, loading } = useSession()
  const [selectedJobId, setSelectedJobId] = useState<string | null>(null)

  if (loading) return null
  if (!session) return <LoginPage />

  if (selectedJobId) {
    return (
      <JobDetailPage
        jobId={selectedJobId}
        onBack={() => setSelectedJobId(null)}
      />
    )
  }
  return <JobListPage onSelectJob={setSelectedJobId} />
}
