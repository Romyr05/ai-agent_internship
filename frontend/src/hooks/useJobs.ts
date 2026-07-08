import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/apiClient'


export function useJobs(filters : {status?:string, campaign?:string} = {})  {
    const params = new URLSearchParams(
        Object.entries(filters).filter(([k,v])=> v != null) as [string,string][]
    )

    const qs = params.toString()

    return useQuery({
        queryKey: ['jobs', filters],
        queryFn: () => api(`/jobs${qs ? `?${qs}` : ''}`),
        refetchInterval : 5000,
        refetchIntervalInBackground: false,
    })
}