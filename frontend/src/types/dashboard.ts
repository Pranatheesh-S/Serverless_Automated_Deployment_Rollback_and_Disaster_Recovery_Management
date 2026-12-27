export type PageId = 'overview' | 'deployments' | 'rollbacks' | 'backups' | 'recoveries' | 'reports' | 'health' | 'audit' | 'settings'
export type HistoryPageId = 'deployments' | 'rollbacks' | 'backups' | 'recoveries' | 'reports' | 'audit'
export type Tone = 'good' | 'warning' | 'neutral' | 'bad'

export interface Activity {
  id: string
  type: 'Deployment' | 'Rollback' | 'Backup' | 'Recovery' | 'Cutover' | 'Validation'
  title: string
  status: string
  tone: Tone
  time: string
  detail?: string
  report?: { requestId?: string; validation?: string; sampleCount?: number }
}

export interface HistoryPage {
  items: Activity[]
  nextCursor: string | null
}

export interface Health {
  status: 'operational' | 'degraded'
  scope: string
}

export interface DashboardSnapshot {
  health: Health
  deployments: HistoryPage
  backups: HistoryPage
  audit: HistoryPage
}