import { useEffect, useState } from "react"
import type { Job, RefinementTurn } from "@/lib/types"
import { clearDraft, EMPTY_SLOT, loadDraft, saveDraft } from "@/lib/draftSlot"
import { useDraft } from "@/hooks/useDraft"
import { useSubmitJobs } from "@/hooks/useSubmitJobs"
import { PlatformCheckboxes } from "@/components/PlatformCheckboxes"
import { ImagePicker } from "@/components/ImagePicker"
import { Button } from "@/components/ui/button"
import { Textarea } from "@/components/ui/textarea"
import { Label } from "@/components/ui/label"
import { Card, CardContent } from "@/components/ui/card"

export function EditorView({
  userId,
  parentJob,
  onBack,
}: {
  userId: string
  parentJob?: Job
  onBack?: () => void
}) {
  // A rejected job loads over the slot; otherwise resume whatever was in it.
  const [initial] = useState(() =>
    parentJob
      ? {
          caption: parentJob.caption_without_utm,
          turns: parentJob.refinement_history ?? [],
          platforms: [],
          images: parentJob.image_urls,
        }
      : loadDraft(userId) ?? EMPTY_SLOT
  )
  const [caption, setCaption] = useState(initial.caption)
  const [turns, setTurns] = useState<RefinementTurn[]>(initial.turns)
  const [promptInput, setPromptInput] = useState("")
  const [platforms, setPlatforms] = useState<string[]>(initial.platforms)
  const [images, setImages] = useState<string[]>(initial.images)
  const [submittedCount, setSubmittedCount] = useState<number | null>(null)

  const draft = useDraft()
  const submit = useSubmitJobs()

  // Opening a rejected job overwrites the draft slot (one slot per user).
  useEffect(() => {
    if (parentJob) saveDraft(userId, initial)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const onGenerate = async (e: React.FormEvent) => {
    e.preventDefault()
    const note = promptInput.trim()
    if (!note || draft.isPending) return
    // First turn sends the prompt alone; refinements reuse the first
    // turn's prompt as the topic and send the new input as the note.
    const body = caption.trim()
      ? {
          prompt: turns[0]?.prompt ?? note,
          previous_caption: caption,
          refinement_note: note,
        }
      : { prompt: note }
    const { caption: next } = await draft.mutateAsync(body)
    const nextTurns = [...turns, { prompt: note, response: next }]
    setCaption(next)
    setTurns(nextTurns)
    setPromptInput("")
    setSubmittedCount(null)
    saveDraft(userId, { caption: next, turns: nextTurns, platforms, images })
  }

  const onEditCaption = (value: string) => {
    setCaption(value)
    saveDraft(userId, { caption: value, turns, platforms, images })
  }

  const onPlatformsChange = (next: string[]) => {
    setPlatforms(next)
    saveDraft(userId, { caption, turns, platforms: next, images })
  }

  const onImagesChange = (next: string[]) => {
    setImages(next)
    saveDraft(userId, { caption, turns, platforms, images: next })
  }

  const canSubmit =
    caption.trim().length > 0 &&
    platforms.length > 0 &&
    images.length > 0 && // required: submit is disabled with zero images
    !submit.isPending

  const onSubmit = async () => {
    if (!canSubmit) return
    const jobs = await submit.mutateAsync({
      caption,
      platforms,
      image_urls: images,
      parent_job_id: parentJob?.job_id,
      refinement_history: turns.length > 0 ? turns.slice(-10) : undefined,
    })
    // Clear the editor; the refinement guide stays visible while the
    // submitted jobs are pending.
    setSubmittedCount(jobs.length)
    setCaption("")
    setPromptInput("")
    setPlatforms([])
    setImages([])
    clearDraft(userId)
  }

  return (
    <div className="mx-auto max-w-5xl p-6">
      <Button variant="ghost" onClick={onBack} className="mb-4 -ml-2">
        ← Back
      </Button>

      <h1 className="mb-6 text-2xl font-semibold">
        {parentJob ? "Revise rejected draft" : "New draft"}
      </h1>

      <div className="grid gap-6 md:grid-cols-[1fr_280px]">
        {/* Drafting surface */}
        <div className="space-y-4">
          {turns.length > 0 && (
            <Card>
              <CardContent className="space-y-2 pt-6">
                <h2 className="text-sm font-medium">Refinement guide</h2>
                {turns.map((t, i) => (
                  <p key={i} className="text-xs text-muted-foreground">
                    <span className="font-medium text-foreground">
                      {i + 1}. {t.prompt}
                    </span>
                    <br />
                    {t.response}
                  </p>
                ))}
              </CardContent>
            </Card>
          )}

          <form onSubmit={onGenerate} className="flex items-start gap-2">
            <Textarea
              className="h-20 min-h-20 flex-1 resize-none"
              value={promptInput}
              onChange={(e) => setPromptInput(e.target.value)}
              placeholder={
                caption.trim()
                  ? "Refine the caption (e.g. make it shorter)…"
                  : "What should the post be about?"
              }
            />
            <Button type="submit" disabled={draft.isPending}>
              {draft.isPending
                ? "Generating…"
                : caption.trim()
                  ? "Refine"
                  : "Generate"}
            </Button>
          </form>
          {draft.error && (
            <p className="text-xs text-destructive">{draft.error.message}</p>
          )}

          <div className="space-y-1.5">
            <Label htmlFor="editor-caption">Caption (editable)</Label>
            <Textarea
              id="editor-caption"
              className="min-h-56"
              value={caption}
              onChange={(e) => onEditCaption(e.target.value)}
              placeholder="Generate a caption above, or write one here."
            />
            <p className="text-xs text-muted-foreground">
              Each platform gets its owntailored version (with the tracking link) at submit, so the
              approved text may differ from what you see here.

              Linkedin - No hashtags
              Facebook - 3 to 5 hashtags
            </p>
          </div>
        </div>

        {/* Right panel: submit controls */}
        <div className="space-y-4">
          <Card>
            <CardContent className="space-y-4 pt-6">
              <h2 className="text-sm font-medium">Send for approval</h2>
              <PlatformCheckboxes value={platforms} onChange={onPlatformsChange} />
              <ImagePicker images={images} onChange={onImagesChange} />
              {images.length === 0 && (
                <p className="text-xs text-muted-foreground">
                  At least one image is required.
                </p>
              )}
              {submit.error && (
                <p className="text-xs text-destructive">
                  {submit.error.message}
                </p>
              )}
              {submittedCount !== null && (
                <p className="text-xs text-muted-foreground">
                  Sent for approval ({submittedCount} draft
                  {submittedCount > 1 ? "s" : ""}).
                </p>
              )}
              <Button
                className="w-full"
                disabled={!canSubmit}
                onClick={onSubmit}
              >
                {submit.isPending ? "Sending…" : "Submit"}
              </Button>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}
