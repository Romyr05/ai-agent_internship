import type { RefinementTurn } from "./types"

// One draft slot per user in localStorage. Per-browser/per-device by
// design (v1): drafts don't survive a different machine or cleared storage.
export interface DraftSlot {
  caption: string
  turns: RefinementTurn[]
  platforms: string[]
  images: string[]
}

export const EMPTY_SLOT: DraftSlot = {
  caption: "",
  turns: [],
  platforms: [],
  images: [],
}

const key = (userId: string) => `draft:${userId}`

export function loadDraft(userId: string): DraftSlot | null {
  try {
    const raw = localStorage.getItem(key(userId))
    if (!raw) return null
    // Field-by-field defaults so slots saved by older versions still load.
    const parsed = JSON.parse(raw)
    return {
      caption: parsed.caption ?? "",
      turns: parsed.turns ?? [],
      platforms: parsed.platforms ?? [],
      images: parsed.images ?? [],
    }
  } catch {
    return null // corrupt slot = start fresh, never crash the editor
  }
}

export function saveDraft(userId: string, slot: DraftSlot) {
  localStorage.setItem(
    key(userId),
    JSON.stringify({ ...slot, turns: slot.turns.slice(-10) })
  )
}

export function clearDraft(userId: string) {
  localStorage.removeItem(key(userId))
}
