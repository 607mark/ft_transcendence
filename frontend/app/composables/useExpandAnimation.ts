export function useExpandAnimation() {
  function beforeExpandEnter(el: Element) {
    const e = el as HTMLElement
    e.style.height = '0'
    e.style.opacity = '0'
    e.style.overflow = 'hidden'
  }

  function onExpandEnter(el: Element, done: () => void) {
    const e = el as HTMLElement
    requestAnimationFrame(() => {
      e.style.transition = 'height 0.22s ease, opacity 0.18s ease'
      e.style.height = e.scrollHeight + 'px'
      e.style.opacity = '1'
      setTimeout(done, 220)
    })
  }

  function afterExpandEnter(el: Element) {
    const e = el as HTMLElement
    e.style.height = ''
    e.style.opacity = ''
    e.style.overflow = ''
    e.style.transition = ''
  }

  function beforeExpandLeave(el: Element) {
    const e = el as HTMLElement
    e.style.height = e.offsetHeight + 'px'
    e.style.overflow = 'hidden'
  }

  function onExpandLeave(el: Element, done: () => void) {
    const e = el as HTMLElement
    requestAnimationFrame(() => {
      e.style.transition = 'height 0.18s ease, opacity 0.14s ease'
      e.style.height = '0'
      e.style.opacity = '0'
      setTimeout(done, 180)
    })
  }

  function afterExpandLeave(_el: Element) {}

  return {
    beforeExpandEnter, onExpandEnter, afterExpandEnter,
    beforeExpandLeave, onExpandLeave, afterExpandLeave,
  }
}
