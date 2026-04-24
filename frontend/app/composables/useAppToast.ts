/**
 * Wrapper around Nuxt UI's useToast with three improvements:
 *
 * 1. Close button (X) on every toast.
 * 2. Wall-clock auto-dismiss: timers tick via setInterval against Date.now(),
 *    so they expire even in background/inactive tabs regardless of browser
 *    throttling or hover-pause on the toast.
 * 3. Max 3 visible toasts: adding a 4th immediately removes the oldest.
 */

const MAX_TOASTS = 3

interface ActiveToast {
  id: string
  timerId: ReturnType<typeof setInterval>
}

// Module-level so the cap and timer list are shared across all component instances.
const activeToasts: ActiveToast[] = []

export function useAppToast() {
  const toast = useToast()

  function _evict(id: string) {
    const idx = activeToasts.findIndex((t) => t.id === id)
    if (idx === -1) return
    clearInterval(activeToasts[idx].timerId)
    activeToasts.splice(idx, 1)
  }

  function add(options: Parameters<typeof toast.add>[0]) {
    const duration = (options.duration ?? 5000) as number

    // Enforce max: remove oldest before adding the new one.
    while (activeToasts.length >= MAX_TOASTS) {
      const oldest = activeToasts[0]
      _evict(oldest.id)
      toast.remove(oldest.id)
    }

    // Hand off to Nuxt UI with duration=0 (permanent) so its own timer never
    // fires; we drive dismissal ourselves. close:true adds the X button.
    const added = toast.add({
      ...options,
      duration: 0,
      close: true,
    })

    const id = added.id
    const startedAt = Date.now()

    const timerId = setInterval(() => {
      // If the user clicked X, Nuxt UI will have already removed it from its
      // list. Detect that and just clean up our side.
      const stillInNuxtUI = toast.toasts.value.some((t) => t.id === id)
      if (!stillInNuxtUI) {
        _evict(id)
        return
      }
      if (Date.now() - startedAt >= duration) {
        _evict(id)
        toast.remove(id)
      }
    }, 200)

    activeToasts.push({ id, timerId })

    return added
  }

  function remove(id: string) {
    _evict(id)
    toast.remove(id)
  }

  return { add, remove }
}
