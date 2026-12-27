/** Operational history response from the future dashboard API adapter. */
export type HistoryType = 'DEPLOYMENT' | 'ROLLBACK' | 'BACKUP' | 'RECOVERY' | 'CUTOVER'
export type HistoryStatus =
  | 'STARTED' | 'SUCCEEDED' | 'FAILED' | 'STOPPED'
  | 'TIMED_OUT' | 'ABORTED' | 'ROLLBACK' | 'PENDING'

export interface HistoryEvent {
  event_id: string
  event_type: HistoryType
  timestamp: string
  resource_id: string
  status: HistoryStatus
  deployment_id?: string
  backup_job_id?: string
  recovery_job_id?: string
  error_code?: string
  error_detail?: string
  backup_event_kind?: 'BACKUP_JOB' | 'COPY_JOB'
  backup_status?: string
  resource_arn?: string
  backup_vault_arn?: string
  recovery_point_arn?: string
  backup_start_time?: string
  backup_completion_time?: string
}

export interface HistoryPage {
  items: HistoryEvent[]
  next_cursor: string | null
}