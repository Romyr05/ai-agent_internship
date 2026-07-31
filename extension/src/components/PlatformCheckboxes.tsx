// Shared by RegenerateForm and EditForm. Casing must stay exactly
// "Linkedin"/"Facebook" — it's sent as the `platforms` body values and a
// mismatch silently drops rows from backend filters.
const PLATFORMS = ["Linkedin", "Facebook"] as const

export function PlatformCheckboxes({
  value,
  onChange,
}: {
  value: string[]
  onChange: (platforms: string[]) => void
}) {
  const toggle = (p: string) =>
    onChange(value.includes(p) ? value.filter((x) => x !== p) : [...value, p])

  return (
    <div className="flex gap-4">
      {PLATFORMS.map((p) => (
        <label key={p} className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            className="h-4 w-4"
            checked={value.includes(p)}
            onChange={() => toggle(p)}
          />
          {p}
        </label>
      ))}
    </div>
  )
}
