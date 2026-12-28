import { useEffect, useRef, useState } from 'react'
import { BrandMark, Icon } from './components/Icon'
import { config } from './config'
import { clearTokens, exchangeCodeForTokens, getStoredTokens, isCognitoConfigured, logoutUrl, startLogin } from './services/auth'
import { dashboardApi } from './services/dashboardApi'
import type { Activity, DashboardSnapshot, HistoryPage, HistoryPageId, PageId } from './types/dashboard'
import './styles.css'

const pages: { id: PageId; label: string; group: string }[] = [
  { id: 'overview', label: 'Overview', group: 'Workspace' },
  { id: 'deployments', label: 'Deployment history', group: 'Operations' },
  { id: 'rollbacks', label: 'Rollback history', group: 'Operations' },
  { id: 'backups', label: 'Backup history', group: 'Operations' },
  { id: 'recoveries', label: 'Recovery jobs', group: 'Operations' },
  { id: 'reports', label: 'Validation reports', group: 'Operations' },
  { id: 'health', label: 'System health', group: 'Observability' },
  { id: 'audit', label: 'Audit history', group: 'Observability' },
  { id: 'settings', label: 'Settings', group: 'System' },
]

function readPage(): PageId {
  return pages.find(page => page.id === window.location.hash.slice(1))?.id || 'overview'
}

function formatTime(iso: string) {
  return new Date(iso).toLocaleString()
}

function Badge({ item }: { item: Pick<Activity, 'status' | 'tone'> }) {
  return <span className={'badge ' + item.tone}><span className="badge-dot"/>{item.status}</span>
}

function Sidebar({ page, navigate, close }: {
  page: PageId; navigate: (id: PageId) => void; close: () => void
}) {
  return <aside className="sidebar" aria-label="Main navigation">
    <div className="brand"><BrandMark/><div><strong>Resilience</strong><span>Operations console</span></div></div>
    <div className="sidebar-scroll">
      {['Workspace', 'Operations', 'Observability', 'System'].map(group => <div className="nav-group" key={group}>
        <div className="nav-heading">{group}</div>
        {pages.filter(item => item.group === group).map(item =>
          <button key={item.id} className={'nav-item ' + (page === item.id ? 'selected' : '')}
            aria-current={page === item.id ? 'page' : undefined}
            onClick={() => { navigate(item.id); close() }}>
            <Icon name={item.id} size={19}/><span>{item.label}</span>
          </button>)}
      </div>)}
    </div>
    <div className="sidebar-footer"><div className="avatar"><Icon name="health" size={19}/></div>
      <div className="profile"><strong>API workspace</strong><span>Read-only views</span></div></div>
  </aside>
}

function ActivityTable({ items, onSelect }: { items: Activity[]; onSelect?: (item: Activity) => void }) {
  if (!items.length) return <div className="empty">No matching records to display.</div>
  return <div className="table-wrap"><table>
    <thead><tr><th>Event</th><th>Type</th><th>Status</th><th>Timestamp</th></tr></thead>
    <tbody>{items.map(item => <tr key={item.id}>
      <td>{onSelect ? <button className="record-link" onClick={() => onSelect(item)}>{item.title}</button> : <strong>{item.title}</strong>}
        <span className="cell-detail">{item.id}</span>
        {item.type === 'Recovery' && ['PENDING', 'STARTED'].includes(item.status) &&
          <progress aria-label="Recovery in progress"/>}</td>
      <td>{item.type}</td><td><Badge item={item}/></td><td className="nowrap">{formatTime(item.time)}</td>
    </tr>)}</tbody>
  </table></div>
}

function LoadError({ retry }: { retry: () => void }) {
  return <section className="panel state-panel" role="alert"><h2>Unable to load operational data</h2>
    <p>Check the configured API address and availability, then retry.</p>
    <button className="outline-button" onClick={retry}>Retry</button></section>
}

function Overview({ navigate }: { navigate: (page: PageId) => void }) {
  const [data, setData] = useState<DashboardSnapshot | null>(null)
  const [failed, setFailed] = useState(false)
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    dashboardApi.overview(controller.signal).then(setData).catch(() => {
      if (!controller.signal.aborted) setFailed(true)
    })
    return () => controller.abort()
  }, [attempt])
  if (failed) return <LoadError retry={() => { setFailed(false); setAttempt(v => v + 1) }}/>
  if (!data) return <div className="panel state-panel" role="status">Loading operational data…</div>
  const latestDeployment = data.deployments.items[0]
  const latestBackup = data.backups.items[0]
  const failures = data.audit.items.filter(item => item.tone === 'bad')
  const cards: { label: string; value: string; note: string; icon: string; color: string; page: PageId }[] = [
    { label: 'Task table health', value: data.health.status === 'operational' ? 'Operational' : 'Degraded', note: 'Task table availability', icon: 'health', color: 'mint', page: 'health' },
    { label: 'Latest deployment', value: latestDeployment?.status || 'No records', note: latestDeployment ? formatTime(latestDeployment.time) : 'No deployment reported', icon: 'deployments', color: 'blue', page: 'deployments' },
    { label: 'Latest backup', value: latestBackup?.status || 'No records', note: latestBackup ? formatTime(latestBackup.time) : 'No backup reported', icon: 'backups', color: 'violet', page: 'backups' },
    { label: 'Recent failures', value: String(failures.length), note: 'Current audit page', icon: 'bell', color: 'amber', page: 'audit' },
  ]
  return <>
    <section className="system-banner"><div className="banner-content">
      <span className="banner-label"><span className="pulse-dot"/> TASK TABLE STATUS</span>
      <h2>{data.health.status === 'operational' ? 'Task table operational' : 'Task table degraded'}</h2>
      <p>Health reflects the task table check returned by the API.</p></div></section>
    <section className="metric-grid" aria-label="Key metrics">{cards.map(card =>
      <button className="metric-card" key={card.label} onClick={() => navigate(card.page)}>
        <span className={'metric-icon ' + card.color}><Icon name={card.icon} size={21}/></span>
        <span className="metric-label">{card.label}</span><strong className="metric-value">{card.value}</strong>
        <span className="metric-note">{card.note}</span></button>)}</section>
    <section className="panel activity-panel"><div className="panel-heading"><div><h2>Recent activity</h2>
      <p>Latest events from the first audit page</p></div>
      <button className="outline-button" onClick={() => navigate('audit')}>Audit history <Icon name="chevron" size={15}/></button></div>
      <ActivityTable items={data.audit.items.slice(0, 5)}/></section>
    <section className="panel alerts-panel"><div className="panel-heading"><div><h2>Recent failures</h2>
      <p>Failed events in the first audit page</p></div></div>
      {failures.length ? failures.map(item => <div className="alert-row" key={item.id}>
        <span className="metric-icon amber small"><Icon name="bell" size={18}/></span>
        <div><strong>{item.title}</strong><span className="cell-detail">{formatTime(item.time)}</span></div>
        <Badge item={item}/></div>) : <div className="empty">No failures on this page.</div>}</section>
  </>
}

function HistoryView({ page }: { page: HistoryPageId }) {
  const [data, setData] = useState<HistoryPage | null>(null)
  const [failed, setFailed] = useState(false)
  const [loadingMore, setLoadingMore] = useState(false)
  const [moreError, setMoreError] = useState(false)
  const [attempt, setAttempt] = useState(0)
  const [search, setSearch] = useState('')
  const [selected, setSelected] = useState<Activity | null>(null)
  const moreController = useRef<AbortController | null>(null)
  useEffect(() => {
    const controller = new AbortController()
    dashboardApi.history(page, undefined, controller.signal).then(setData).catch(() => {
      if (!controller.signal.aborted) setFailed(true)
    })
    return () => { controller.abort(); moreController.current?.abort() }
  }, [page, attempt])
  async function loadMore() {
    if (!data?.nextCursor || loadingMore) return
    const controller = new AbortController()
    moreController.current = controller
    setLoadingMore(true); setMoreError(false)
    try {
      const next = await dashboardApi.history(page, data.nextCursor, controller.signal)
      setData(previous => previous && ({ items: [...previous.items, ...next.items.filter(item => !previous.items.some(old => old.id === item.id))], nextCursor: next.nextCursor }))
    } catch { if (!controller.signal.aborted) setMoreError(true) }
    finally { if (!controller.signal.aborted) setLoadingMore(false) }
  }
  if (failed) return <LoadError retry={() => { setFailed(false); setAttempt(v => v + 1) }}/>
  if (!data) return <div className="panel state-panel" role="status">Loading history…</div>
  const filtered = data.items.filter(item => (item.title + ' ' + item.status + ' ' + item.id).toLowerCase().includes(search.toLowerCase()))
  return <section className="panel history-panel">
    <div className="panel-heading"><div><h2>{pages.find(p => p.id === page)?.label}</h2>
      <p>Operational records from the configured API</p></div>
      <label className="search-label">Filter loaded records<input type="search" value={search}
        onChange={e => setSearch(e.target.value)} placeholder="Search records"/></label></div>
    <ActivityTable items={filtered} onSelect={setSelected}/>
    {data.nextCursor && <div className="pagination"><button className="outline-button" disabled={loadingMore} onClick={loadMore}>
      {loadingMore ? 'Loading…' : 'Load more'}</button>
      {moreError && <span role="alert">Could not load the next page. Try again.</span>}</div>}
    {selected && <section className="record-detail" aria-label="Selected record details">
      <div className="panel-heading"><div><h2>{selected.title}</h2><p>{selected.detail || 'Record details'}</p></div>
        <button className="outline-button" onClick={() => setSelected(null)}>Close details</button></div>
      <dl><div><dt>Record ID</dt><dd>{selected.id}</dd></div>
        <div><dt>Timestamp</dt><dd>{formatTime(selected.time)}</dd></div>
        <div><dt>Status</dt><dd><Badge item={selected}/></dd></div>
        {selected.report?.requestId && <div><dt>Recovery request</dt><dd>{selected.report.requestId}</dd></div>}
        {selected.report?.validation && <div><dt>Validation check</dt><dd>{selected.report.validation}</dd></div>}
        {selected.report?.sampleCount !== undefined && <div><dt>Sample count</dt><dd>{selected.report.sampleCount}</dd></div>}
      </dl>
    </section>}
    {(page === 'recoveries' || page === 'rollbacks') && <ActionNotice operation={page === 'recoveries' ? 'recovery' : 'rollback'}/>}
  </section>
}

function ActionNotice({ operation }: { operation: 'recovery' | 'rollback' }) {
  const dialog = useRef<HTMLDialogElement>(null)
  return <div className="action-notice">
    <button className="outline-button" onClick={() => dialog.current?.showModal()}>Review {operation} action</button>
    <dialog ref={dialog} className="action-dialog" aria-labelledby="action-title">
      <h2 id="action-title">Review {operation} action</h2>
      <p>This operation is unavailable in the read-only dashboard. No changes will be made.</p>
      <button className="outline-button" onClick={() => dialog.current?.close()}>Close</button>
    </dialog>
  </div>
}

function HealthView() {
  const [health, setHealth] = useState<Awaited<ReturnType<typeof dashboardApi.health>> | null>(null)
  const [failed, setFailed] = useState(false)
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    dashboardApi.health(controller.signal).then(setHealth).catch(() => { if (!controller.signal.aborted) setFailed(true) })
    return () => controller.abort()
  }, [attempt])
  if (failed) return <LoadError retry={() => { setFailed(false); setAttempt(v => v + 1) }}/>
  if (!health) return <div className="panel state-panel" role="status">Loading health…</div>
  return <section className="panel settings-panel"><h2>Service health</h2>
    <p>Health currently covers task table availability.</p>
    <div className="readiness-row"><span>Task table</span><Badge item={{ status: health.status.toUpperCase(), tone: health.status === 'operational' ? 'good' : 'bad' }}/></div>
    <div className="settings-note">Scope: {health.scope}</div></section>
}

export default function App() {
  const [page, setPage] = useState<PageId>(readPage)
  const [menu, setMenu] = useState(false)
  const [revision, setRevision] = useState(0)
  const cognitoEnabled = isCognitoConfigured(config)
  const [authed, setAuthed] = useState<boolean>(() => !cognitoEnabled || Boolean(getStoredTokens()))
  const [authError, setAuthError] = useState<string | null>(null)
  useEffect(() => {
    if (!cognitoEnabled) return
    const params = new URLSearchParams(window.location.search)
    const code = params.get('code')
    if (!code) return
    window.history.replaceState({}, document.title, window.location.pathname + window.location.hash)
    exchangeCodeForTokens(config, code)
      .then(() => { setAuthed(true); setAuthError(null) })
      .catch(() => setAuthError('Sign-in could not be completed. Please try again.'))
  }, [cognitoEnabled])
  useEffect(() => {
    const onHash = () => setPage(readPage())
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])
  if (cognitoEnabled && !authed) {
    return <main className="login-page"><section className="login-card">
      <div className="login-brand"><BrandMark/><div><strong>Resilience</strong><span>Operations console</span></div></div>
      <h1>Sign in to continue</h1>
      <p>Authenticate with Amazon Cognito to view deployment, backup, and recovery history.</p>
      {authError && <p role="alert">{authError}</p>}
      <button className="primary-button" onClick={() => void startLogin(config)}>Sign in with Cognito</button>
    </section></main>
  }
  function handleSignOut() {
    clearTokens()
    setAuthed(false)
    if (cognitoEnabled) window.location.assign(logoutUrl(config))
  }
  function navigate(id: PageId) { setPage(id); window.location.hash = id }
  const title = pages.find(p => p.id === page)?.label || 'Overview'
  return <div className="app-shell">
    <div className={'sidebar-shell ' + (menu ? 'open' : '')}>
      {menu && <button className="scrim" aria-label="Close navigation" onClick={() => setMenu(false)}/>}
      <Sidebar page={page} navigate={navigate} close={() => setMenu(false)}/>
    </div>
    <div className="workspace"><header className="topbar">
      <button className="icon-button mobile-menu" onClick={() => setMenu(v => !v)} aria-label="Toggle navigation" aria-expanded={menu}><Icon name="menu"/></button>
      <div className="breadcrumb"><span>Console</span><Icon name="chevron" size={14}/><strong>{title}</strong></div>
      <div className="top-actions"><span className="demo-pill"><span/> Read-only API</span>
        {cognitoEnabled && <button className="outline-button" onClick={handleSignOut}><Icon name="logout" size={16}/> Sign out</button>}</div>
    </header>
    <main className="content"><div className="page-heading"><div><div className="eyebrow">CLOUD OPERATIONS</div>
      <h1>{page === 'overview' ? 'Operations overview' : title}</h1>
      <p>{page === 'overview' ? 'Monitor deployment, backup and recovery activity in one place.' : 'Review ' + title.toLowerCase() + '.'}</p>
    </div>{page !== 'settings' && <button className="outline-button refresh-button" onClick={() => setRevision(v => v + 1)}><Icon name="refresh" size={17}/> Refresh</button>}</div>
    {page === 'settings' ? <section className="panel settings-panel"><h2>Connection settings</h2>
      <p>API address configured for this build.</p><div className="readiness-row"><span>API base URL</span><strong>{config.apiBaseUrl || 'Same origin'}</strong></div>
      <div className="settings-note">Administrator operations are unavailable in this read-only workspace.</div></section>
      : page === 'overview' ? <Overview key={revision} navigate={navigate}/>
      : page === 'health' ? <HealthView key={revision}/>
      : <HistoryView key={page + ':' + revision} page={page}/>}
    <footer className="content-footer">Resilience Operations Console <span>Read-only workspace</span></footer>
    </main></div>
  </div>
}