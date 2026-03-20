export type WaveformVariant = 'original' | 'mastered'

function fillRoundBar(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  r: number,
) {
  const rad = Math.min(r, w / 2, h / 2)
  ctx.beginPath()
  ctx.moveTo(x + rad, y)
  ctx.arcTo(x + w, y, x + w, y + h, rad)
  ctx.arcTo(x + w, y + h, x, y + h, rad)
  ctx.arcTo(x, y + h, x, y, rad)
  ctx.arcTo(x, y, x + w, y, rad)
  ctx.closePath()
  ctx.fill()
}

export function drawWaveformBars(
  canvas: HTMLCanvasElement,
  peaks: number[],
  variant: WaveformVariant,
  progress: number,
  isPlaying: boolean,
) {
  const ctx = canvas.getContext('2d')
  if (!ctx || peaks.length === 0) return

  const dpr = window.devicePixelRatio || 1
  const rect = canvas.getBoundingClientRect()
  const cssW = Math.max(1, Math.floor(rect.width))
  const cssH = Math.max(1, Math.floor(rect.height))
  canvas.width = Math.floor(cssW * dpr)
  canvas.height = Math.floor(cssH * dpr)
  ctx.setTransform(1, 0, 0, 1, 0, 0)
  ctx.scale(dpr, dpr)

  const w = cssW
  const h = cssH
  ctx.clearRect(0, 0, w, h)
  const barW = 3
  const gap = 3
  const cx = h / 2
  const denom = w > 0 ? w : 1

  peaks.forEach((p, i) => {
    const x = i * (barW + gap)
    if (x > w) return
    const barH = Math.max(2, p * h * 0.9)
    const isPlayed = x / denom <= progress
    if (isPlayed) {
      ctx.fillStyle = variant === 'mastered' ? '#5eead4' : 'oklch(0.92 0.01 180)'
    } else {
      ctx.fillStyle =
        variant === 'mastered' ? 'rgba(94, 234, 212, 0.12)' : 'rgba(255, 255, 255, 0.06)'
    }
    fillRoundBar(ctx, x, cx - barH / 2, barW, barH, 2)
  })

  if (isPlaying && progress > 0) {
    const px = progress * w
    ctx.strokeStyle = '#5eead4'
    ctx.lineWidth = 1
    ctx.beginPath()
    ctx.moveTo(px, 0)
    ctx.lineTo(px, h)
    ctx.stroke()
  }
}
