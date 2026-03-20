import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import { Separator } from '@/components/ui/separator'
import { STAGE_LABELS } from '@/features/mastering/constants'
import { cn } from '@/lib/utils'

type SignalPathCardProps = {
  visible: boolean
  label: string
  pct: number
  activeStage: number
}

export function SignalPathCard({ visible, label, pct, activeStage }: SignalPathCardProps) {
  if (!visible) return null

  return (
    <Card className="overflow-hidden border-primary/20 bg-card/60">
      <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2 space-y-0">
        <CardTitle className="font-heading text-lg tracking-tight">Signal path</CardTitle>
        <Badge variant="secondary" className="font-mono text-[0.65rem] uppercase tracking-widest">
          {Math.round(pct)}%
        </Badge>
      </CardHeader>
      <CardContent className="space-y-4">
        <p className="font-mono text-xs text-muted-foreground">{label}</p>
        <Progress value={pct} className="h-1.5" />
        <Separator className="bg-border/60" />
        <ol className="grid gap-2 sm:grid-cols-2">
          {STAGE_LABELS.map((name, i) => {
            const done = activeStage > i
            const active = activeStage === i
            return (
              <li
                key={name}
                className={cn(
                  'flex items-center gap-2 rounded-md border px-2 py-1.5 font-mono text-[0.65rem] uppercase tracking-wide transition-colors',
                  done && 'border-primary/20 bg-primary/5 text-muted-foreground',
                  active &&
                    'border-primary/50 bg-primary/10 text-foreground ring-1 ring-primary/30',
                  !done &&
                    !active &&
                    'border-transparent bg-muted/20 text-muted-foreground/70',
                )}
              >
                <span className="text-[0.6rem] text-muted-foreground">{String(i + 1).padStart(2, '0')}</span>
                <span className="truncate">{name}</span>
              </li>
            )
          })}
        </ol>
      </CardContent>
    </Card>
  )
}
