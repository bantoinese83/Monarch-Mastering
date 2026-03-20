let shared: AudioContext | null = null

export function getAudioContext(): AudioContext {
  if (!shared) {
    shared = new (window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext)()
  }
  return shared
}
