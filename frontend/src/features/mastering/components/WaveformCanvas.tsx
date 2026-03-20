import { useEffect, useRef } from 'react'

import {
  drawWaveformBars,
  type WaveformVariant,
} from '@/features/mastering/audio/waveformDraw'

type WaveformCanvasProps = {
  peaks: number[] | null
  variant: WaveformVariant
  progress: number
  isPlaying: boolean
  className?: string
}

export function WaveformCanvas({
  peaks,
  variant,
  progress,
  isPlaying,
  className,
}: WaveformCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const wrapRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const canvas = canvasRef.current
    const wrap = wrapRef.current
    if (!canvas || !wrap) return

    const paint = () => {
      if (peaks && peaks.length > 0) {
        drawWaveformBars(canvas, peaks, variant, progress, isPlaying)
      } else {
        const ctx = canvas.getContext('2d')
        const dpr = window.devicePixelRatio || 1
        const rect = canvas.getBoundingClientRect()
        const cssW = Math.max(1, Math.floor(rect.width))
        const cssH = Math.max(1, Math.floor(rect.height))
        canvas.width = Math.floor(cssW * dpr)
        canvas.height = Math.floor(cssH * dpr)
        if (ctx) {
          ctx.setTransform(1, 0, 0, 1, 0, 0)
          ctx.clearRect(0, 0, canvas.width, canvas.height)
        }
      }
    }

    const ro = new ResizeObserver(() => paint())
    ro.observe(wrap)
    paint()
    return () => ro.disconnect()
  }, [peaks, variant, progress, isPlaying])

  return (
    <div ref={wrapRef} className={className}>
      <canvas
        ref={canvasRef}
        className="block h-[100px] w-full cursor-pointer rounded-md bg-muted/30"
        aria-hidden={!(peaks && peaks.length > 0)}
      />
    </div>
  )
}
