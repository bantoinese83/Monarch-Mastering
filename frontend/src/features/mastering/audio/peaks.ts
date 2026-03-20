import { getAudioContext } from '@/features/mastering/audio/audioContext'

export async function decodePeaks(audioData: ArrayBuffer, bars: number): Promise<number[]> {
  const ctx = getAudioContext()
  if (ctx.state === 'suspended') await ctx.resume()
  const buffer = await ctx.decodeAudioData(audioData.slice(0))
  const channelData = buffer.getChannelData(0)
  const numBars = Math.max(8, bars)
  const step = Math.max(1, Math.floor(channelData.length / numBars))
  const peaks: number[] = []
  for (let i = 0; i < numBars; i++) {
    let max = 0
    const start = i * step
    for (let j = 0; j < step && start + j < channelData.length; j++) {
      const val = Math.abs(channelData[start + j] ?? 0)
      if (val > max) max = val
    }
    peaks.push(max)
  }
  return peaks
}
