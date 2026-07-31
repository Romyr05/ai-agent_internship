import type { RefinementTurn } from "./types"

// One draft slot per user in localStorage. Per-browser/per-device by
// design (v1): drafts don't survive a different machine or cleared storage.

// One platform's editable caption plus its generate/refine history.
export interface PlatformBox {
  caption: string
  turns: RefinementTurn[]
}

export interface DraftSlot {
  platforms: string[]
  // Keyed by platform. Accumulating cache: unchecking a platform keeps its
  // box so re-checking restores the text; submit filters to selected only.
  boxes: Record<string, PlatformBox>
  images: string[]
  publishAt: string | null
  withLink: boolean
}

export const EMPTY_SLOT: DraftSlot = {
  platforms: [],
  boxes: {},
  images: [],
  publishAt: null,
  withLink: true,
}

const key = (userId: string) => `draft:${userId}`

export function loadDraft(userId: string): DraftSlot | null {
  try {
    const raw = localStorage.getItem(key(userId))
    if (!raw) return null
    // Field-by-field defaults so slots saved by older versions still load
    // (old-shape slots surface as empty boxes, not a crash).
    const parsed = JSON.parse(raw)
    return {
      platforms: parsed.platforms ?? [],
      boxes: parsed.boxes ?? {},
      images: parsed.images ?? [],
      publishAt: parsed.publishAt ?? null,
      withLink: parsed.withLink ?? true,
    }
  } catch {
    return null // corrupt slot = start fresh, never crash the editor
  }
}

export function saveDraft(userId: string, slot: DraftSlot) {
  const boxes = Object.fromEntries(
    Object.entries(slot.boxes).map(([platform, box]) => [
      platform,
      { ...box, turns: box.turns.slice(-10) },
    ])
  )
  localStorage.setItem(key(userId), JSON.stringify({ ...slot, boxes }))
}

export function clearDraft(userId: string) {
  localStorage.removeItem(key(userId))
}
