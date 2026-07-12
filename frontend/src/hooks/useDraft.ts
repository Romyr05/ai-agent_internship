import { useMutation } from '@tanstack/react-query'
import { api } from '../lib/apiClient'

interface DraftVars {
    prompt: string
    previous_caption?: string
    refinement_note?: string
}

// Stateless drafting call — the result goes into editor state, owns no
// query key.
export function useDraft() {
    return useMutation<{ caption: string }, Error, DraftVars>({
        mutationFn: (body) =>
            api('/draft', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(body),
            }),
    })
}
