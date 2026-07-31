import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/apiClient'
import type { Job } from '../lib/types'

export function useJobHistory(jobId: string) {
    return useQuery<Job[]>({
        queryKey: ['job', jobId, 'history'],
        queryFn: () => api(`/jobs/${jobId}/history`),
    })
}
