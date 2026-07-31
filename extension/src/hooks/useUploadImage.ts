import { useMutation } from '@tanstack/react-query'
import { api } from '../lib/apiClient'

// One-shot upload: POST /images with multipart/form-data, returns the
// public URL. No query key — the caller holds the URL in form state until
// the regenerate/edit submit fires.
export function useUploadImage() {
    return useMutation<{ image_url: string }, Error, File>({
        mutationFn: (file) => {
            const form = new FormData()
            // field name must be "image" — matches backend post_images()
            form.append('image', file)
            return api('/images', { method: 'POST', body: form })
        },
    })
}
