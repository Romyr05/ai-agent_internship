import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/apiClient'
import type { Job } from '../lib/types'

export function useJob(jobId: string) {
    return useQuery<Job>({
        queryKey: ['job', jobId],
        queryFn: () => api(`/jobs/${jobId}`),
        refetchInterval: 5000,
        refetchIntervalInBackground: false,
    })
}
