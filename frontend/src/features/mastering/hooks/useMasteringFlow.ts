import { useCallback, useRef, useState } from 'react'

import { fetchTaskStatus, postMaster } from '@/features/mastering/api/client'
import { STAGE_COUNT, STAGE_LABELS } from '@/features/mastering/constants'
import type { TaskPayload } from '@/features/mastering/types'

const HANDOFF = 'Handoff to render engine'
const COMPLETE = 'Signal chain complete'

const delay = (ms: number) => new Promise<void>((r) => setTimeout(r, ms))

export function useMasteringFlow() {
  const [file, setFileState] = useState<File | null>(null)
  const [dropzoneHidden, setDropzoneHidden] = useState(false)
  const [processingVisible, setProcessingVisible] = useState(false)
  const [isProcessing, setIsProcessing] = useState(false)
  const [progressLabel, setProgressLabel] = useState('Ready')
  const [progressPct, setProgressPct] = useState(0)
  const [stageIndex, setStageIndex] = useState(-1)
  const [result, setResult] = useState<TaskPayload | null>(null)
  const [taskId, setTaskId] = useState<string | null>(null)

  const cancelledRef = useRef(false)

  const reset = useCallback(() => {
    cancelledRef.current = true
    setFileState(null)
    setDropzoneHidden(false)
    setProcessingVisible(false)
    setIsProcessing(false)
    setProgressLabel('Ready')
    setProgressPct(0)
    setStageIndex(-1)
    setResult(null)
    setTaskId(null)
  }, [])

  const selectFile = useCallback((f: File) => {
    cancelledRef.current = false
    setFileState(f)
    setDropzoneHidden(true)
    setResult(null)
    setTaskId(null)
    setProcessingVisible(false)
    setProgressLabel('Ready')
    setProgressPct(0)
    setStageIndex(-1)
  }, [])

  const clearFile = useCallback(() => {
    cancelledRef.current = true
    setFileState(null)
    setDropzoneHidden(false)
    setProcessingVisible(false)
    setIsProcessing(false)
    setProgressLabel('Ready')
    setProgressPct(0)
    setStageIndex(-1)
    setResult(null)
    setTaskId(null)
  }, [])

  const startMastering = useCallback(async (): Promise<{ error?: string }> => {
    if (!file) return { error: 'Choose a file first.' }
    cancelledRef.current = false
    setIsProcessing(true)
    setProcessingVisible(true)
    setResult(null)
    setProgressPct(0)
    setProgressLabel(HANDOFF)
    setStageIndex(-1)
    const stageRef = { current: -1 }

    const started = await postMaster(file)
    if (!started.ok) {
      setIsProcessing(false)
      setProcessingVisible(false)
      return { error: started.message }
    }

    setTaskId(started.taskId)

    const pollLoop = async (tid: string): Promise<{ error?: string } | undefined> => {
      if (cancelledRef.current) return undefined
      const res = await fetchTaskStatus(tid)
      if (cancelledRef.current) return undefined
      if (!res.ok) {
        setIsProcessing(false)
        setProcessingVisible(false)
        return { error: res.message }
      }
      const { data } = res
      if (data.status === 'processing') {
        stageRef.current = Math.min(STAGE_COUNT - 1, stageRef.current + 1)
        const si = stageRef.current
        setStageIndex(si)
        const pct = si >= 0 ? Math.floor(((si + 1) / STAGE_COUNT) * 100) : 0
        setProgressPct(pct)
        setProgressLabel(STAGE_LABELS[si] ?? 'Rendering…')
        await delay(1500)
        return pollLoop(tid)
      }
      if (data.status === 'completed') {
        setIsProcessing(false)
        setProgressPct(100)
        setProgressLabel(COMPLETE)
        setStageIndex(STAGE_COUNT - 1)
        setResult(data)
        return undefined
      }
      if (data.status === 'error') {
        setIsProcessing(false)
        setProcessingVisible(false)
        return {
          error: data.error ?? 'Processing stopped. Try another file.',
        }
      }
      await delay(1000)
      return pollLoop(tid)
    }

    return (await pollLoop(started.taskId)) ?? {}
  }, [file])

  return {
    file,
    selectFile,
    clearFile,
    reset,
    dropzoneHidden,
    processingVisible,
    isProcessing,
    progressLabel,
    progressPct,
    stageIndex,
    result,
    taskId,
    startMastering,
  }
}
