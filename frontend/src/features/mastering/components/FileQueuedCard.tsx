import { FileAudio } from 'lucide-react'

import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { formatBytes } from '@/lib/format'
import { cn } from '@/lib/utils'

type FileQueuedCardProps = {
  visible: boolean
  file: File | null
  onRemove: () => void
}

export function FileQueuedCard({ visible, file, onRemove }: FileQueuedCardProps) {
  if (!visible || !file) return null

  return (
    <Card className="border-border/80 bg-muted/10">
      <CardContent className="flex flex-wrap items-center gap-4 pt-6">
        <div
          className={cn(
            'flex size-11 shrink-0 items-center justify-center rounded-lg',
            'bg-primary/15 text-primary',
          )}
        >
          <FileAudio className="size-5" aria-hidden />
        </div>
        <div className="min-w-0 flex-1">
          <p className="truncate font-medium text-foreground">{file.name}</p>
          <p className="font-mono text-xs text-muted-foreground">
            {formatBytes(file.size)} · ready to render
          </p>
        </div>
        <Button type="button" variant="ghost" size="sm" onClick={onRemove}>
          Remove
        </Button>
      </CardContent>
    </Card>
  )
}
