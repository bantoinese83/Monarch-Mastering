import { useEffect, useRef, useState } from 'react'
import { toast } from 'sonner'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { decodePeaks } from '@/features/mastering/audio/peaks'
import { FileQueuedCard } from '@/features/mastering/components/FileQueuedCard'
import { OutputDeck } from '@/features/mastering/components/OutputDeck'
import { SignalPathCard } from '@/features/mastering/components/SignalPathCard'
import { UploadDropCard } from '@/features/mastering/components/UploadDropCard'
import { useEngineHealth } from '@/features/mastering/hooks/useEngineHealth'
import { useMasteringFlow } from '@/features/mastering/hooks/useMasteringFlow'

export function MasteringApp() {
  const online = useEngineHealth()
  const flow = useMasteringFlow()
  const [originalPeaks, setOriginalPeaks] = useState<number[] | null>(null)
  const [masteredPeaks, setMasteredPeaks] = useState<number[] | null>(null)
  const toastedTaskId = useRef<string | null>(null)

  useEffect(() => {
    if (!flow.file) {
      queueMicrotask(() => setOriginalPeaks(null))
      return
    }
    let cancelled = false
    void flow.file.arrayBuffer().then((buf) => {
      void decodePeaks(buf, 200).then((peaks) => {
        if (!cancelled) setOriginalPeaks(peaks)
      })
    })
    return () => {
      cancelled = true
    }
  }, [flow.file])

  useEffect(() => {
    if (!flow.result?.download_url) {
      queueMicrotask(() => setMasteredPeaks(null))
      return
    }
    let cancelled = false
    void fetch(flow.result.download_url)
      .then((r) => {
        if (!r.ok) throw new Error('fetch')
        return r.arrayBuffer()
      })
      .then((buf) => decodePeaks(buf, 200))
      .then((peaks) => {
        if (!cancelled) setMasteredPeaks(peaks)
      })
      .catch(() => {
        toast.warning('Master is ready, but the preview could not load. You can still export.')
      })
    return () => {
      cancelled = true
    }
  }, [flow.result])

  useEffect(() => {
    const id = flow.result?.id
    if (id && toastedTaskId.current !== id) {
      toastedTaskId.current = id
      toast.success('Mastering finished. Compare below or export.')
    }
  }, [flow.result])

  const run = async () => {
    const { error } = await flow.startMastering()
    if (error) toast.error(error)
  }

  const resetAll = () => {
    toastedTaskId.current = null
    flow.reset()
    setOriginalPeaks(null)
    setMasteredPeaks(null)
  }

  return (
    <div className="relative min-h-svh">
      <div
        className="pointer-events-none fixed inset-0 -z-10 opacity-[0.4]"
        style={{
          backgroundImage: `
            linear-gradient(rgba(94, 234, 212, 0.03) 1px, transparent 1px),
            linear-gradient(90deg, rgba(94, 234, 212, 0.03) 1px, transparent 1px)
          `,
          backgroundSize: '48px 48px',
        }}
      />

      <a
        href="#session"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-primary focus:px-3 focus:py-2 focus:text-primary-foreground"
      >
        Skip to session
      </a>

      <header className="sticky top-0 z-40 border-b border-border/60 bg-background/80 backdrop-blur-md">
        <div className="mx-auto flex max-w-3xl items-center justify-between gap-4 px-4 py-4 sm:px-6">
          <div className="flex items-baseline gap-2">
            <span className="font-heading text-xl tracking-[0.2em] text-foreground">MONARCH</span>
            <span className="font-mono text-[0.6rem] uppercase tracking-[0.25em] text-primary">
              mastering
            </span>
          </div>
          <Badge
            variant="outline"
            className={online ? 'border-primary/40 text-primary' : 'border-amber-500/50 text-amber-400'}
          >
            {online === null && 'Checking…'}
            {online === true && 'Engine online'}
            {online === false && 'Offline'}
          </Badge>
        </div>
      </header>

      <main id="session" className="mx-auto max-w-3xl space-y-8 px-4 py-10 sm:px-6 sm:py-14">
        <section className="space-y-4">
          <h1 className="font-heading text-4xl leading-[0.95] tracking-tight text-foreground sm:text-5xl">
            Shape the final
            <span className="block bg-gradient-to-r from-primary via-teal-200 to-sky-300 bg-clip-text text-transparent">
              loud print.
            </span>
          </h1>
          <p className="max-w-xl text-sm leading-relaxed text-muted-foreground">
            One upload runs the full chain — dynamics, imaging, harmonic weight, and true-peak safety —
            tuned for streaming-ready balance.
          </p>
        </section>

        <section className="space-y-6">
          <UploadDropCard hidden={flow.dropzoneHidden} onFile={flow.selectFile} />
          <FileQueuedCard visible={Boolean(flow.file)} file={flow.file} onRemove={flow.clearFile} />

          <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
            <Button
              type="button"
              size="lg"
              className="w-full font-heading tracking-wider sm:w-auto sm:min-w-[200px]"
              disabled={!flow.file || flow.isProcessing}
              onClick={() => void run()}
            >
              {flow.isProcessing ? 'Rendering…' : 'Render master'}
            </Button>
            <p className="text-center text-xs text-muted-foreground sm:text-left">
              Typical run: about one to three minutes.
            </p>
          </div>

          <SignalPathCard
            visible={flow.processingVisible}
            label={flow.progressLabel}
            pct={flow.progressPct}
            activeStage={flow.stageIndex}
          />

          <OutputDeck
            visible={Boolean(flow.result)}
            result={flow.result}
            originalPeaks={originalPeaks}
            masteredPeaks={masteredPeaks}
            onNewSession={resetAll}
          />
        </section>
      </main>

      <footer className="border-t border-border/40 py-8 text-center">
        <p className="font-mono text-[0.6rem] uppercase tracking-[0.2em] text-muted-foreground">
          Monarch · vector DSP pipeline
        </p>
      </footer>
    </div>
  )
}
