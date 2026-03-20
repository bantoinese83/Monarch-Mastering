import type { ApiDetail } from '@/features/mastering/types'

export function formatBytes(bytes: number): string {
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export function formatApiDetail(detail: ApiDetail): string {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    const parts = detail
      .map((item) => (item && typeof item.msg === 'string' ? item.msg : null))
      .filter(Boolean)
    return parts.length > 0 ? parts.join(' ') : 'Something went wrong. Please try again.'
  }
  return 'Something went wrong. Please try again.'
}
