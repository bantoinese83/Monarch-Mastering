import { useEffect, useState } from 'react'

import { fetchHealth } from '@/features/mastering/api/client'

export function useEngineHealth(pollMs = 12_000) {
  const [online, setOnline] = useState<boolean | null>(null)

  useEffect(() => {
    let cancelled = false
    const run = async () => {
      const ok = await fetchHealth()
      if (!cancelled) setOnline(ok)
    }
    void run()
    const id = window.setInterval(() => void run(), pollMs)
    return () => {
      cancelled = true
      window.clearInterval(id)
    }
  }, [pollMs])

  return online
}
