export interface TaskStats {
  initial_lufs: number
  lufs: number
  peak_db: number
  dr: number
  stereo_width: number
  process_time: number
}

export interface TaskPayload {
  id: string
  status: string
  original_filename?: string | null
  stats?: TaskStats | null
  download_url?: string | null
  original_url?: string | null
  error?: string | null
}

export type ApiDetail = string | { msg?: string }[] | unknown
