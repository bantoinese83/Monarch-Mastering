import { Upload } from 'lucide-react'
import { useId, useRef } from 'react'

import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { ACCEPT_AUDIO } from '@/features/mastering/constants'
import { cn } from '@/lib/utils'

type UploadDropCardProps = {
  hidden: boolean
  onFile: (file: File) => void
}

export function UploadDropCard({ hidden, onFile }: UploadDropCardProps) {
  const inputId = useId()
  const inputRef = useRef<HTMLInputElement>(null)

  if (hidden) return null

  return (
    <Card
      className={cn(
        'border-dashed border-primary/25 bg-card/40 transition-colors',
        'hover:border-primary/40',
      )}
    >
      <CardHeader>
        <CardTitle className="font-heading text-xl tracking-tight">Load source</CardTitle>
        <CardDescription>
          WAV, MP3, FLAC, AIFF, or OGG — up to about 50 MB.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <input
          ref={inputRef}
          id={inputId}
          type="file"
          accept={ACCEPT_AUDIO}
          className="sr-only"
          onChange={(e) => {
            const f = e.target.files?.[0]
            if (f) onFile(f)
          }}
        />
        <div
          role="presentation"
          className={cn(
            'flex flex-col items-center gap-4 rounded-lg border border-border/60 bg-muted/15 px-6 py-12 text-center transition-colors',
          )}
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault()
            const f = e.dataTransfer.files[0]
            if (f) onFile(f)
          }}
        >
          <div className="flex size-14 items-center justify-center rounded-full bg-primary/15 text-primary">
            <Upload className="size-7" aria-hidden />
          </div>
          <div className="space-y-1">
            <p className="text-sm font-medium text-foreground">Drop a mix here</p>
            <p className="text-xs text-muted-foreground">or browse from your device</p>
          </div>
          <Button
            type="button"
            variant="secondary"
            size="sm"
            onClick={() => inputRef.current?.click()}
          >
            Browse files
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}
