import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../lib/apiClient'
import type { Job, RefinementTurn } from '../lib/types'

interface SubmitVars {
    caption: string
    platforms: string[]
    image_urls: string[]
    parent_job_id?: string
    refinement_history?: RefinementTurn[]
}

export function useSubmitJobs() {
    const qc = useQueryClient()
    return useMutation<Job[], Error, SubmitVars>({
        mutationFn: (body) =>
            api('/submit', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(body),
            }),
        onSuccess: (_data, vars) => {
            qc.invalidateQueries({ queryKey: ['jobs'] })
            // ['job', parentId] is a prefix of the history key, so the
            // lineage refreshes too.
            if (vars.parent_job_id)
                qc.invalidateQueries({ queryKey: ['job', vars.parent_job_id] })
        },
    })
}
