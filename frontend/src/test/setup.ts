import '@testing-library/jest-dom'

// Polyfill ResizeObserver for Radix UI components in jsdom
global.ResizeObserver = class ResizeObserver {
  observe() {}
  unobserve() {}
  disconnect() {}
}

// Polyfill PointerEvent for Radix UI components in jsdom
if (!globalThis.PointerEvent) {
  class PointerEvent extends Event {
    pointerType = 'mouse'
    isPrimary = true
    pointerId = 1
    width = 1
    height = 1
    pressure = 0.5
    tiltX = 0
    tiltY = 0
    twist = 0
    tangentialPressure = 0
    constructor(type: string, init?: PointerEventInit) {
      super(type, init)
    }
    getCoalescedEvents() { return [] }
    getPredictedEvents() { return [] }
  }
  globalThis.PointerEvent = PointerEvent as unknown as typeof globalThis.PointerEvent
}

// Polyfill hasPointerCapture for jsdom
if (!Element.prototype.hasPointerCapture) {
  Element.prototype.hasPointerCapture = () => false
  Element.prototype.setPointerCapture = () => {}
  Element.prototype.releasePointerCapture = () => {}
}

