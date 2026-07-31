import { useMutation } from '@tanstack/react-query'
import { api } from '../lib/apiClient'

interface DraftVars {
    prompt: string
    platform: string
    with_link: boolean
    previous_caption?: string
    refinement_note?: string
}

// Stateless drafting call — the result goes into editor state, owns no
// query key. One instance per platform box, so each box has its own
// pending/error state.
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
