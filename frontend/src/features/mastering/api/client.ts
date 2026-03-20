import type { ApiDetail, TaskPayload } from '@/features/mastering/types'
import { formatApiDetail } from '@/lib/format'

export async function fetchHealth(): Promise<boolean> {
  try {
    const res = await fetch('/api/health', { method: 'GET' })
    return res.ok
  } catch {
    return false
  }
}

export async function postMaster(file: File): Promise<{ ok: true; taskId: string } | { ok: false; message: string }> {
  const formData = new FormData()
  formData.append('file', file)
  let res: Response
  try {
    res = await fetch('/api/master', { method: 'POST', body: formData })
  } catch {
    return { ok: false, message: 'We can’t reach the server. Check your connection and try again.' }
  }
  let data: { task_id?: string; detail?: ApiDetail }
  try {
    data = await res.json()
  } catch {
    return { ok: false, message: 'The server sent an unexpected response. Try again.' }
  }
  if (!res.ok) {
    return { ok: false, message: formatApiDetail(data.detail) }
  }
  if (!data.task_id) {
    return { ok: false, message: 'We couldn’t start mastering. Please try again.' }
  }
  return { ok: true, taskId: data.task_id }
}

export async function fetchTaskStatus(
  taskId: string,
): Promise<{ ok: true; data: TaskPayload } | { ok: false; message: string }> {
  let res: Response
  try {
    res = await fetch(`/api/status/${taskId}`)
  } catch {
    return { ok: false, message: 'Lost connection while mastering. Check your network.' }
  }
  let data: TaskPayload & { detail?: ApiDetail }
  try {
    data = await res.json()
  } catch {
    return { ok: false, message: 'Received an invalid response from the server.' }
  }
  if (!res.ok) {
    return { ok: false, message: formatApiDetail(data.detail) }
  }
  return { ok: true, data }
}
