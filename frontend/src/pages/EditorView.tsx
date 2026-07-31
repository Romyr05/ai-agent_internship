import { useEffect, useState } from "react"
import type { Job } from "@/lib/types"
import {
  clearDraft,
  EMPTY_SLOT,
  loadDraft,
  saveDraft,
  type DraftSlot,
  type PlatformBox,
} from "@/lib/draftSlot"
import { useDraft } from "@/hooks/useDraft"
import { useSubmitJobs } from "@/hooks/useSubmitJobs"
import { PlatformCheckboxes } from "@/components/PlatformCheckboxes"
import { ImagePicker } from "@/components/ImagePicker"
import { Button } from "@/components/ui/button"
import { Textarea } from "@/components/ui/textarea"
import { Label } from "@/components/ui/label"
import { Card, CardContent } from "@/components/ui/card"

// State holds a UTC ISO string, but a datetime-local input shows and reads
// local wall-clock time. Shift the UTC instant by the local offset so the
// input displays the same time the user picked (no drift on re-render).
function utcToLocalInput(iso: string): string {
  const d = new Date(iso)
  d.setMinutes(d.getMinutes() - d.getTimezoneOffset())
  return d.toISOString().slice(0, 16)
}

const EMPTY_BOX: PlatformBox = { caption: "", turns: [] }

// Each box owns its LLM mutation, so two platforms can generate
// concurrently with independent pending/error states.
function PlatformBoxEditor({
  platform,
  box,
  withLink,
  onChange,
}: {
  platform: string
  box: PlatformBox
  withLink: boolean
  onChange: (next: PlatformBox) => void
}) {
  const draft = useDraft()
  const [note, setNote] = useState("")
  const hasCaption = box.caption.trim().length > 0

  const onGenerate = async (e: React.SubmitEvent<HTMLFormElement>) => {
    e.preventDefault()
    const text = note.trim()
    if (!text || draft.isPending) return
    // Empty box: the note is the prompt. Non-empty: reuse the first turn's
    // prompt as the topic and send the note as the refinement instruction.
    const body = hasCaption
      ? {
          prompt: box.turns[0]?.prompt ?? text,
          platform,
          with_link: withLink,
          previous_caption: box.caption,
          refinement_note: text,
        }
      : { prompt: text, platform, with_link: withLink }
    const { caption } = await draft.mutateAsync(body)
    onChange({
      caption,
      turns: [...box.turns, { prompt: text, response: caption }],
    })
    setNote("")
  }

  return (
    <div className="space-y-1.5 rounded-md border p-3">
      <Label htmlFor={`caption-${platform}`}>{platform}</Label>
      <form onSubmit={onGenerate} className="flex items-start gap-2">
        <Textarea
          className="h-16 min-h-16 flex-1 resize-none"
          value={note}
          onChange={(e) => setNote(e.target.value)}
          placeholder={
            hasCaption
              ? "Refine this caption (e.g. make it shorter)…"
              : `What should the ${platform} post be about?`
          }
        />
        <Button type="submit" disabled={draft.isPending}>
          {draft.isPending
            ? "Generating…"
            : hasCaption
              ? "Refine"
              : "Generate"}
        </Button>
      </form>
      {draft.error && (
        <p className="text-xs text-destructive">{draft.error.message}</p>
      )}
      <Textarea
        id={`caption-${platform}`}
        className="min-h-40"
        value={box.caption}
        onChange={(e) => onChange({ ...box, caption: e.target.value })}
        placeholder="Generate above, or write the caption here."
      />
    </div>
  )
}

export function EditorView({
  userId,
  parentJob,
  onBack,
  onHistory,
  onSubmitted,
}: {
  userId: string
  parentJob?: Job
  onBack?: () => void
  onHistory?: () => void
  onSubmitted?: (batchId: string | null) => void
}) {
  // A rejected job loads over the slot (its platform preselected, its
  // caption in that platform's box); otherwise resume whatever was in it.
  const [initial] = useState<DraftSlot>(() =>
    parentJob
      ? {
          platforms: [parentJob.platform],
          boxes: {
            [parentJob.platform]: {
              caption: parentJob.caption_without_utm,
              turns: [],
            },
          },
          images: parentJob.image_urls,
          publishAt: null,
          withLink: parentJob.with_link ?? true,
        }
      : loadDraft(userId) ?? EMPTY_SLOT
  )
  const [platforms, setPlatforms] = useState<string[]>(initial.platforms)
  const [boxes, setBoxes] = useState<Record<string, PlatformBox>>(initial.boxes)
  const [images, setImages] = useState<string[]>(initial.images)
  const [publishAt, setPublishAt] = useState<string | null>(initial.publishAt)
  const [withLink, setWithLink] = useState<boolean>(initial.withLink)
  const [submittedCount, setSubmittedCount] = useState<number | null>(null)

  const submit = useSubmitJobs()

  const hasPlatforms = platforms.length > 0

  // Opening a rejected job overwrites the draft slot (one slot per user).
  useEffect(() => {
    if (parentJob) saveDraft(userId, initial)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const onPlatformsChange = (next: string[]) => {
    setPlatforms(next)
    saveDraft(userId, { platforms: next, boxes, images, publishAt, withLink })
  }

  const onBoxChange = (platform: string, next: PlatformBox) => {
    const nextBoxes = { ...boxes, [platform]: next }
    setBoxes(nextBoxes)
    saveDraft(userId, { platforms, boxes: nextBoxes, images, publishAt, withLink })
  }

  const onImagesChange = (next: string[]) => {
    setImages(next)
    saveDraft(userId, { platforms, boxes, images: next, publishAt, withLink })
  }

  const onPublishAtChange = (next: string | null) => {
    setPublishAt(next)
    saveDraft(userId, { platforms, boxes, images, publishAt: next, withLink })
  }

  const onWithLinkChange = (next: boolean) => {
    setWithLink(next)
    saveDraft(userId, { platforms, boxes, images, publishAt, withLink: next })
  }

  // Why the button is disabled, in the marketer's words. Empty list = can
  // submit. Images never block: text-only posts are allowed.
  const submitReasons = [
    ...(!hasPlatforms ? ["Select at least one platform"] : []),
    ...platforms
      .filter((p) => !(boxes[p]?.caption.trim()))
      .map((p) => `${p} caption is empty`),
  ]
  const canSubmit = submitReasons.length === 0 && !submit.isPending

  const onSubmit = async () => {
    if (!canSubmit) return
    // Keys are exactly the selected platforms; the value is the exact text sent.
    const captions = Object.fromEntries(
      platforms.map((p) => [p, boxes[p].caption])
    )
    const jobs = await submit.mutateAsync({
      captions,
      image_urls: images,
      parent_job_id: parentJob?.job_id,
      publish_at: publishAt,
      with_link: withLink,
    })
    setSubmittedCount(jobs.length)
    setPlatforms([])
    setBoxes({})
    setImages([])
    setPublishAt(null)
    setWithLink(true)
    clearDraft(userId)
    onSubmitted?.(jobs[0]?.batch_id ?? null)
  }

  return (
    <div className="mx-auto max-w-5xl p-6">
      <div className="mb-4 flex items-center justify-between">
        {/* The editor is the home page: Back only exists when arriving
            from a revise flow; History is always reachable. */}
        {parentJob ? (
          <Button variant="ghost" onClick={onBack} className="-ml-2">
            ← Back
          </Button>
        ) : (
          <span />
        )}
        <Button variant="outline" onClick={onHistory}>
          History
        </Button>
      </div>

      <h1 className="mb-6 text-2xl font-semibold">
        {parentJob ? "Revise rejected draft" : "New draft"}
      </h1>

      <div className="grid gap-6 md:grid-cols-[1fr_280px]">
        {/* Drafting surface: one editable box per selected platform. */}
        <div className="space-y-4">
          {!hasPlatforms && (
            <p className="text-sm text-muted-foreground">
              Select a platform on the right to start drafting.
            </p>
          )}
          {platforms.map((p) => (
            <PlatformBoxEditor
              key={p}
              platform={p}
              box={boxes[p] ?? EMPTY_BOX}
              withLink={withLink}
              onChange={(next) => onBoxChange(p, next)}
            />
          ))}
          {hasPlatforms && withLink && (
            <p className="text-xs text-muted-foreground">
              The {"{{LINK}}"} placeholder becomes the tracking link when
              sent (added automatically if missing). Each box is sent to its
              platform exactly as shown.
            </p>
          )}
          {hasPlatforms && !withLink && (
            <p className="text-xs text-muted-foreground">
              No link mode: captions are sent exactly as written — no
              tracking link is added.
            </p>
          )}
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
                  Optional — posts can be text-only.
                </p>
              )}
              <div className="space-y-1.5">
                <Label>Tracking link</Label>
                <div className="flex gap-2">
                  <Button
                    type="button"
                    variant={withLink ? "default" : "outline"}
                    onClick={() => onWithLinkChange(true)}
                  >
                    Include link
                  </Button>
                  <Button
                    type="button"
                    variant={!withLink ? "default" : "outline"}
                    onClick={() => onWithLinkChange(false)}
                  >
                    No link
                  </Button>
                </div>
              </div>
              <div className="space-y-1.5">
                <Label>Publish</Label>
                <div className="flex gap-2">
                  <Button
                    type="button"
                    variant={publishAt === null ? "default" : "outline"}
                    onClick={() => onPublishAtChange(null)}
                  >
                    Now
                  </Button>
                  <Button
                    type="button"
                    variant={publishAt !== null ? "default" : "outline"}
                    onClick={() => onPublishAtChange(new Date().toISOString())}
                  >
                    Schedule
                  </Button>
                </div>
                {publishAt !== null && (
                  <input
                    type="datetime-local"
                    className="w-full rounded border px-2 py-1 text-sm"
                    value={utcToLocalInput(publishAt)}
                    onChange={(e) =>
                      onPublishAtChange(
                        e.target.value
                          ? new Date(e.target.value).toISOString()
                          : null
                      )
                    }
                  />
                )}
              </div>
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
              {submitReasons.length > 0 && (
                <ul className="space-y-0.5 text-xs text-muted-foreground">
                  {submitReasons.map((reason) => (
                    <li key={reason}>{reason}</li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}
