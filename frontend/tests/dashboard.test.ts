import { describe, expect, it, vi } from 'vitest'
import { createDashboardApi, parseHistory, statusTone } from '../src/services/dashboardApi'

const event = {
  event_id: 'event-1', event_type: 'RECOVERY', status: 'STARTED', timestamp: '2026-01-01T00:00:00Z',
}

function json(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
}

describe('dashboard API', () => {
  it('maps history and passes the cursor to a read-only request', async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(json({ data: { items: [event], next_cursor: 'next' } }))
    const page = await createDashboardApi('http://localhost:4000/', fetcher).history('recoveries', 'a+b')
    expect(page.items[0]).toMatchObject({ id: 'event-1', type: 'Recovery', tone: 'warning' })
    expect(page.nextCursor).toBe('next')
    expect(fetcher).toHaveBeenCalledWith('http://localhost:4000/dashboard/recoveries?limit=50&cursor=a%2Bb',
      expect.objectContaining({ method: 'GET' }))
  })

  it('maps validation reports separately', () => {
    const page = parseHistory({ data: { items: [{
      report_id: 'report-1', status: 'VALIDATED', timestamp: event.timestamp,
    }], next_cursor: null } }, 'reports')
    expect(page.items[0]).toMatchObject({ id: 'report-1', type: 'Validation', tone: 'good' })
  })

  it('rejects malformed responses and HTTP errors', async () => {
    expect(() => parseHistory({ data: { items: [null], next_cursor: null } }, 'audit')).toThrow()
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(json({}, 503))
    await expect(createDashboardApi('http://localhost', fetcher).history('audit')).rejects.toThrow('503')
  })

  it('accepts a scoped degraded health response', async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(json({ data: { status: 'degraded', scope: 'task_table' } }, 503))
    await expect(createDashboardApi('http://localhost', fetcher).health()).resolves.toEqual({
      status: 'degraded', scope: 'task_table',
    })
  })

  it('only reads data when loading the overview', async () => {
    const fetcher = vi.fn<typeof fetch>().mockImplementation(async input => {
      const url = String(input)
      return url.endsWith('/health')
        ? json({ data: { status: 'operational', scope: 'task_table' } })
        : json({ data: { items: [], next_cursor: null } })
    })
    const overview = await createDashboardApi('http://localhost', fetcher).overview()
    expect(overview.health.status).toBe('operational')
    expect(fetcher).toHaveBeenCalledTimes(4)
    expect(fetcher.mock.calls.every(([, options]) => options?.method === 'GET')).toBe(true)
  })

  it('uses neutral styling for unknown statuses', () => {
    expect(statusTone('UNKNOWN')).toBe('neutral')
  })
})