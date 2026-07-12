import { useRef, useState } from "react"
import { useUploadImage } from "@/hooks/useUploadImage"
import { Button } from "@/components/ui/button"

const MAX_IMAGES = 10
const VISIBLE_THUMBS = 4

// Manages the image pool for the form in progress: the parent job's images
// plus any uploaded this session. Any image can be removed; the submit
// button enforces the ≥1-image contract. The first image is the primary.
export function ImagePicker({
  images,
  onChange,
}: {
  images: string[]
  onChange: (urls: string[]) => void
}) {
  const upload = useUploadImage()
  const fileRef = useRef<HTMLInputElement>(null)
  const [expanded, setExpanded] = useState(false)

  const visible = expanded ? images : images.slice(0, VISIBLE_THUMBS)
  const hiddenCount = images.length - visible.length

  const onFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file || images.length >= MAX_IMAGES) return
    const { image_url } = await upload.mutateAsync(file)
    onChange([...images, image_url])
    e.target.value = "" // allow re-picking the same file
  }

  // Removing the last image is allowed — the submit button is what
  // enforces the ≥1-image contract, not the picker.
  const remove = (url: string) => {
    onChange(images.filter((u) => u !== url))
  }

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap gap-3">
        {visible.map((url, i) => (
          <div key={url} className="relative">
            <img
              src={url}
              alt=""
              className="h-24 w-24 rounded-md border object-cover"
            />
            {i === 0 && (
              <span className="absolute bottom-1 left-1 rounded bg-black/60 px-1 text-[10px] text-white">
                primary
              </span>
            )}
            <button
              type="button"
              onClick={() => remove(url)}
              aria-label="Remove image"
              className="absolute -right-2 -top-2 flex h-5 w-5 items-center justify-center rounded-full bg-destructive text-xs text-white"
            >
              ×
            </button>
          </div>
        ))}
        {!expanded && hiddenCount > 0 && (
          <button
            type="button"
            onClick={() => setExpanded(true)}
            className="flex h-24 w-24 items-center justify-center rounded-md border bg-muted text-sm text-muted-foreground hover:bg-accent"
          >
            +{hiddenCount} more
          </button>
        )}
      </div>
      {expanded && images.length > VISIBLE_THUMBS && (
        <button
          type="button"
          onClick={() => setExpanded(false)}
          className="text-xs text-muted-foreground underline"
        >
          Show less
        </button>
      )}

      <input
        ref={fileRef}
        type="file"
        accept="image/*"
        className="hidden"
        onChange={onFile}
      />
      <div className="flex items-center gap-2">
        <Button
          type="button"
          variant="outline"
          size="sm"
          disabled={upload.isPending || images.length >= MAX_IMAGES}
          onClick={() => fileRef.current?.click()}
        >
          {upload.isPending ? "Uploading…" : "Add image"}
        </Button>
        <span className="text-xs text-muted-foreground">
          {images.length}/{MAX_IMAGES} images
        </span>
      </div>
      {images.length >= MAX_IMAGES && (
        <p className="text-xs text-muted-foreground">
          Maximum of {MAX_IMAGES} images reached.
        </p>
      )}
      {upload.error && (
        <p className="text-xs text-destructive">{upload.error.message}</p>
      )}
    </div>
  )
}
