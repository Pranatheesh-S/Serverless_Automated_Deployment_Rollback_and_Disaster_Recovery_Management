import { config } from '../config'
import { getStoredTokens } from './auth'
import type { Activity, DashboardSnapshot, Health, HistoryPage, HistoryPageId, Tone } from '../types/dashboard'

const eventTypes: Record<string, Activity['type']> = {
  DEPLOYMENT: 'Deployment', ROLLBACK: 'Rollback', BACKUP: 'Backup',
  RECOVERY: 'Recovery', CUTOVER: 'Cutover',
}

function object(value: unknown): Record<string, unknown> {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('Unexpected API response.')
  return value as Record<string, unknown>
}

function requiredString(value: unknown): string {
  if (typeof value !== 'string' || !value) throw new Error('Unexpected API response.')
  return value
}

export function statusTone(status: string): Tone {
  if (['SUCCEEDED', 'VALIDATED', 'OPERATIONAL'].includes(status.toUpperCase())) return 'good'
  if (['FAILED', 'TIMED_OUT', 'ABORTED', 'STOPPED', 'DEGRADED'].includes(status.toUpperCase())) return 'bad'
  if (['STARTED', 'PENDING', 'ROLLBACK'].includes(status.toUpperCase())) return 'warning'
  return 'neutral'
}

export function parseHistory(value: unknown, page: HistoryPageId): HistoryPage {
  const data = object(object(value).data)
  if (!Array.isArray(data.items) || !(data.next_cursor === null || typeof data.next_cursor === 'string')) {
    throw new Error('Unexpected API response.')
  }
  const items = data.items.map((raw: unknown): Activity => {
    const item = object(raw)
    const report = page === 'reports'
    const type = report ? 'Validation' : eventTypes[requiredString(item.event_type)]
    if (!type) throw new Error('Unexpected event type.')
    const id = requiredString(report ? item.report_id : item.event_id)
    const time = requiredString(item.timestamp)
    if (!Number.isFinite(Date.parse(time))) throw new Error('Unexpected event timestamp.')
    const status = requiredString(item.status)
    return {
      id, type, time, status, tone: statusTone(status), title: type + ' event',
      detail: typeof item.error_detail === 'string' ? item.error_detail : undefined,
      report: report ? {
        requestId: typeof item.request_id === 'string' ? item.request_id : undefined,
        validation: typeof item.validation === 'string' ? item.validation : undefined,
        sampleCount: typeof item.sample_count === 'number' ? item.sample_count : undefined,
      } : undefined,
    }
  })
  return { items, nextCursor: data.next_cursor as string | null }
}

export function createDashboardApi(
  baseUrl: string,
  fetcher: typeof fetch = fetch,
  getToken: () => string | null = () => getStoredTokens()?.idToken ?? null,
) {
  const base = baseUrl.replace(/\/+$/, '')
  async function get(path: string, signal?: AbortSignal, allowDegraded = false): Promise<unknown> {
    const token = getToken()
    const headers: Record<string, string> = { Accept: 'application/json' }
    if (token) headers.Authorization = `Bearer ${token}`
    const response = await fetcher(base + '/dashboard/' + path, {
      method: 'GET', headers, signal,
    })
    if (!response.ok && !(allowDegraded && response.status === 503)) {
      throw new Error('Dashboard request failed (' + response.status + ').')
    }
    const body: unknown = await response.json()
    return body
  }
  async function history(page: HistoryPageId, cursor?: string, signal?: AbortSignal): Promise<HistoryPage> {
    const query = new URLSearchParams({ limit: '50' })
    if (cursor) query.set('cursor', cursor)
    return parseHistory(await get(page + '?' + query.toString(), signal), page)
  }
  async function health(signal?: AbortSignal): Promise<Health> {
    const data = object(object(await get('health', signal, true)).data)
    if (data.status !== 'operational' && data.status !== 'degraded') throw new Error('Health information unavailable.')
    return { status: data.status, scope: requiredString(data.scope) }
  }
  async function overview(signal?: AbortSignal): Promise<DashboardSnapshot> {
    const [healthResult, deployments, backups, audit] = await Promise.all([
      health(signal), history('deployments', undefined, signal),
      history('backups', undefined, signal), history('audit', undefined, signal),
    ])
    return { health: healthResult, deployments, backups, audit }
  }
  return { history, health, overview }
}

export const dashboardApi = createDashboardApi(config.apiBaseUrl)