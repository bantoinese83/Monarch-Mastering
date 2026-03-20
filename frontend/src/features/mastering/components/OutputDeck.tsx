import { useCallback, useEffect, useRef, useState } from 'react'

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from '@/components/ui/card'
import { Separator } from '@/components/ui/separator'
import { getAudioContext } from '@/features/mastering/audio/audioContext'
import { WaveformCanvas } from '@/features/mastering/components/WaveformCanvas'
import type { TaskPayload } from '@/features/mastering/types'

type OutputDeckProps = {
  visible: boolean
  result: TaskPayload | null
  originalPeaks: number[] | null
  masteredPeaks: number[] | null
  onNewSession: () => void
}

export function OutputDeck({
  visible,
  result,
  originalPeaks,
  masteredPeaks,
  onNewSession,
}: OutputDeckProps) {
  const audioOrigRef = useRef<HTMLAudioElement>(null)
  const audioMasterRef = useRef<HTMLAudioElement>(null)
  const rafRef = useRef<number | null>(null)
  const modeRef = useRef<'original' | 'mastered'>('original')

  const [mode, setMode] = useState<'original' | 'mastered'>('original')
  const [playing, setPlaying] = useState(false)
  const [progress, setProgress] = useState(0)

  useEffect(() => {
    modeRef.current = mode
  }, [mode])

  useEffect(() => {
    if (!result?.original_url || !result.download_url) return
    const o = audioOrigRef.current
    const m = audioMasterRef.current
    if (o) o.src = result.original_url
    if (m) m.src = result.download_url
  }, [result])

  const stopRaf = useCallback(() => {
    if (rafRef.current !== null) {
      cancelAnimationFrame(rafRef.current)
      rafRef.current = null
    }
  }, [])

  useEffect(() => {
    if (!playing) {
      stopRaf()
      return
    }
    const loop = () => {
      const m = modeRef.current
      const el = m === 'original' ? audioOrigRef.current : audioMasterRef.current
      const d = el?.duration
      const t = el?.currentTime
      if (d && d > 0 && t !== undefined) {
        setProgress(t / d)
      }
      rafRef.current = requestAnimationFrame(loop)
    }
    rafRef.current = requestAnimationFrame(loop)
    return stopRaf
  }, [playing, stopRaf])

  const togglePlay = useCallback(async () => {
    const ctx = getAudioContext()
    if (ctx.state === 'suspended') await ctx.resume()
    const el = mode === 'original' ? audioOrigRef.current : audioMasterRef.current
    if (!el?.src) return
    if (playing) {
      el.pause()
      setPlaying(false)
      return
    }
    try {
      await el.play()
      setPlaying(true)
    } catch {
      setPlaying(false)
    }
  }, [mode, playing])

  const switchMode = useCallback(
    async (next: 'original' | 'mastered') => {
      const prevEl = mode === 'original' ? audioOrigRef.current : audioMasterRef.current
      const nextEl = next === 'original' ? audioOrigRef.current : audioMasterRef.current
      const t = prevEl?.currentTime ?? 0
      if (playing && prevEl) prevEl.pause()
      setMode(next)
      modeRef.current = next
      if (nextEl) {
        nextEl.currentTime = t
        if (playing) {
          try {
            await nextEl.play()
          } catch {
            setPlaying(false)
          }
        }
      }
    },
    [mode, playing],
  )

  useEffect(() => {
    if (visible) return
    queueMicrotask(() => {
      setPlaying(false)
      setProgress(0)
      setMode('original')
    })
  }, [visible])

  if (!visible || !result) return null

  const stats = result.stats

  return (
    <Card className="border-primary/25 bg-card/80 shadow-lg shadow-primary/5">
      <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-3">
        <CardTitle className="font-heading text-xl tracking-tight">Output report</CardTitle>
        <Button type="button" variant="outline" size="sm" onClick={onNewSession}>
          New session
        </Button>
      </CardHeader>
      <CardContent className="space-y-6">
        {stats ? (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {[
              { k: 'Loudness', v: `${stats.lufs}`, u: 'LUFS' },
              { k: 'True peak', v: `${stats.peak_db}`, u: 'dBTP' },
              { k: 'Dynamics', v: `${stats.dr}`, u: 'DR' },
              { k: 'Width', v: `${stats.stereo_width}`, u: '%' },
            ].map((row) => (
              <div
                key={row.k}
                className="rounded-lg border border-border/60 bg-muted/20 px-3 py-3 text-center"
              >
                <p className="text-[0.65rem] font-medium uppercase tracking-widest text-muted-foreground">
                  {row.k}
                </p>
                <p className="font-heading text-2xl tracking-tight text-foreground">
                  {row.v}
                  <span className="ml-1 font-mono text-xs text-primary">{row.u}</span>
                </p>
              </div>
            ))}
          </div>
        ) : (
          <Alert>
            <AlertTitle>Measurements pending</AlertTitle>
            <AlertDescription>Stats were not attached to this response.</AlertDescription>
          </Alert>
        )}

        <div className="space-y-2">
          <p className="font-mono text-[0.65rem] uppercase tracking-widest text-muted-foreground">
            Source
          </p>
          <WaveformCanvas
            peaks={originalPeaks}
            variant="original"
            progress={mode === 'original' ? progress : 0}
            isPlaying={playing && mode === 'original'}
          />
        </div>
        <div className="space-y-2">
          <p className="font-mono text-[0.65rem] uppercase tracking-widest text-muted-foreground">
            Master
          </p>
          <WaveformCanvas
            peaks={masteredPeaks}
            variant="mastered"
            progress={mode === 'mastered' ? progress : 0}
            isPlaying={playing && mode === 'mastered'}
          />
        </div>

        <Separator />

        <div className="flex flex-wrap gap-2">
          <Button
            type="button"
            variant={mode === 'original' ? 'default' : 'outline'}
            size="sm"
            onClick={() => void switchMode('original')}
          >
            A · Source
          </Button>
          <Button
            type="button"
            variant={mode === 'mastered' ? 'default' : 'outline'}
            size="sm"
            onClick={() => void switchMode('mastered')}
          >
            B · Master
          </Button>
          <Button type="button" variant="secondary" size="sm" onClick={() => void togglePlay()}>
            {playing ? 'Pause' : 'Play'}
          </Button>
        </div>
      </CardContent>
      <CardFooter className="flex flex-col gap-3 border-t border-border/60 bg-muted/10 sm:flex-row">
        <Button
          type="button"
          className="w-full sm:flex-1"
          onClick={() => {
            if (result.download_url) window.location.assign(result.download_url)
          }}
        >
          Download WAV
        </Button>
        <Button
          type="button"
          variant="outline"
          className="w-full sm:flex-1"
          onClick={() => {
            if (result.id) window.location.assign(`/api/export/mp3/${result.id}`)
          }}
        >
          Download MP3
        </Button>
      </CardFooter>
      <audio ref={audioOrigRef} className="hidden" preload="metadata" />
      <audio ref={audioMasterRef} className="hidden" preload="metadata" />
    </Card>
  )
}
