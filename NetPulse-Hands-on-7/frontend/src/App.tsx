import { useEffect, useState } from 'react'
import { Activity, ArrowDownRight, ArrowUpRight, Check, CircleAlert, CircleCheck, Database, Network, Plus, RefreshCw, Router, Search, Server, Waypoints, X } from 'lucide-react'
import { getDevices } from './api'
import type { Device, DeviceFilters, DeviceStatus, DeviceType } from './api'
import { Analytics } from './Analytics'
import { DeviceForm } from './DeviceForm'
import './App.css'

type LoadState = 'loading' | 'ready' | 'error'
const emptyFilters: DeviceFilters = { search: '', status: '', deviceType: '' }

function DeviceIcon({ type }: { type: Device['device_type'] }) {
  if (type === 'router') return <Router size={17} />
  if (type === 'server') return <Server size={17} />
  return <Waypoints size={17} />
}

function App() {
  const [devices, setDevices] = useState<Device[]>([])
  const [state, setState] = useState<LoadState>('loading')
  const [filteredDevices, setFilteredDevices] = useState<Device[]>([])
  const [filteredState, setFilteredState] = useState<LoadState>('loading')
  const [filters, setFilters] = useState<DeviceFilters>(emptyFilters)
  const [refresh, setRefresh] = useState(0)
  const [updatedAt, setUpdatedAt] = useState<Date | null>(null)
  const [formOpen, setFormOpen] = useState(false)
  const [notice, setNotice] = useState('')
  const hasFilters = Boolean(filters.search.trim() || filters.status || filters.deviceType)

  useEffect(() => {
    const controller = new AbortController()

    async function loadDevices() {
      setState('loading')
      try {
        const result = await getDevices(emptyFilters, controller.signal)
        setDevices(result)
        setUpdatedAt(new Date())
        setState('ready')
      } catch {
        if (!controller.signal.aborted) setState('error')
      }
    }

    void loadDevices()
    return () => controller.abort()
  }, [refresh])

  useEffect(() => {
    if (!hasFilters) return
    const controller = new AbortController()
    const timer = window.setTimeout(async () => {
      try {
        setFilteredDevices(await getDevices(filters, controller.signal))
        setFilteredState('ready')
      } catch {
        if (!controller.signal.aborted) setFilteredState('error')
      }
    }, 200)
    return () => { window.clearTimeout(timer); controller.abort() }
  }, [filters, hasFilters, refresh])

  const online = devices.filter((device) => device.status === 'online').length
  const offline = devices.filter((device) => device.status === 'offline').length
  const value = (count: number) => state === 'ready' ? count : '--'
  const connection = state === 'ready' ? 'Connected' : state === 'error' ? 'Unavailable' : 'Connecting'
  const visibleDevices = hasFilters ? filteredDevices : devices
  const listState = hasFilters ? filteredState : state

  function changeFilters(next: DeviceFilters) {
    setFilteredState('loading')
    setFilters(next)
  }

  function reloadInventory() {
    setFilteredState('loading')
    setRefresh((current) => current + 1)
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <span className="brand-mark"><Activity size={21} strokeWidth={2.2} /></span>
            <div><span className="brand-name">NetPulse</span><span className="brand-subtitle">NETWORK OPERATIONS</span></div>
          </div>
          <div className="topbar-right">
            <span className={`connection ${state}`}><span className="connection-dot" />{connection}</span>
            <span className="topbar-divider" />
            <span className="workspace-label">Inventory workspace</span>
          </div>
        </div>
      </header>

      <main className="workspace">
        <div className="breadcrumb"><span>WORKSPACE</span><span className="breadcrumb-slash">/</span><strong>INVENTORY</strong></div>
        <div className="page-heading">
          <div><p className="eyebrow">NETWORK OVERVIEW</p><h1>Device inventory</h1><p className="page-subtitle">Registered network assets</p></div>
          <div className="heading-actions"><button className="refresh-button" type="button" title="Refresh inventory" aria-label="Refresh inventory" onClick={reloadInventory} disabled={state === 'loading'}>
            <RefreshCw size={17} className={state === 'loading' ? 'spinning' : ''} />
          </button><button className="primary-button" type="button" onClick={() => { setNotice(''); setFormOpen(true) }}><Plus size={17} />Add device</button></div>
        </div>

        {notice && <div className="success-notice" role="status"><Check size={17} /><span>{notice}</span><button className="icon-button" type="button" title="Dismiss" aria-label="Dismiss" onClick={() => setNotice('')}><X size={16} /></button></div>}

        <section className="metrics" aria-label="Device summary" aria-live="polite">
          <article className="metric metric-total"><div className="metric-top"><span>Total devices</span><span className="metric-icon"><Network size={17} /></span></div><div className="metric-value">{value(devices.length)}</div><div className="metric-caption"><Database size={13} /> Registered inventory</div></article>
          <article className="metric metric-online"><div className="metric-top"><span>Online devices</span><span className="metric-icon"><CircleCheck size={17} /></span></div><div className="metric-value">{value(online)}</div><div className="metric-caption"><ArrowUpRight size={14} /> Online status</div></article>
          <article className="metric metric-offline"><div className="metric-top"><span>Offline devices</span><span className="metric-icon"><CircleAlert size={17} /></span></div><div className="metric-value">{value(offline)}</div><div className="metric-caption"><ArrowDownRight size={14} /> Offline status</div></article>
        </section>

        <Analytics refresh={refresh} onRetry={reloadInventory} />

        <section className="inventory" aria-labelledby="inventory-title">
          <div className="inventory-heading">
            <div><div className="section-label"><span className="section-marker" />DEVICE DIRECTORY</div><h2 id="inventory-title">{hasFilters ? 'Matching devices' : 'All devices'} <span className="count">{listState === 'ready' ? visibleDevices.length : '--'}</span></h2></div>
            <div className="updated">{updatedAt && state === 'ready' ? `Updated ${updatedAt.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}` : connection}</div>
          </div>
          <div className="filters" aria-label="Device filters">
            <label className="search-control"><span>Search</span><div className="search-input"><Search size={16} /><input type="search" value={filters.search} onChange={(event) => changeFilters({ ...filters, search: event.target.value })} placeholder="Search name or IP" /></div></label>
            <label className="filter-control"><span>Status</span><select value={filters.status} onChange={(event) => changeFilters({ ...filters, status: event.target.value as DeviceStatus | '' })}><option value="">All statuses</option><option value="online">Online</option><option value="offline">Offline</option></select></label>
            <label className="filter-control"><span>Device type</span><select value={filters.deviceType} onChange={(event) => changeFilters({ ...filters, deviceType: event.target.value as DeviceType | '' })}><option value="">All types</option><option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option></select></label>
            <button type="button" className="clear-button" disabled={!hasFilters} onClick={() => changeFilters(emptyFilters)}>Clear filters</button>
          </div>
          {listState === 'loading' && <div className="state-message" role="status">Loading devices...</div>}
          {listState === 'error' && <div className="state-message error-message" role="alert"><CircleAlert size={19} /><div><strong>Unable to load devices</strong><span>Check the API connection and try again.</span></div><button type="button" onClick={reloadInventory}>Retry</button></div>}
          {listState === 'ready' && visibleDevices.length === 0 && <div className="state-message"><Network size={19} /><span>{hasFilters ? 'No devices match your filters.' : 'No devices found.'}</span></div>}
          {listState === 'ready' && visibleDevices.length > 0 && <div className="table-scroll"><table><thead><tr><th scope="col">DEVICE ID</th><th scope="col">NAME</th><th scope="col">TYPE</th><th scope="col">IP ADDRESS</th><th scope="col">STATUS</th></tr></thead><tbody>
            {visibleDevices.map((device) => <tr key={device.device_id}>
              <td className="device-id">{device.device_id}</td>
              <td><div className="device-name"><span className={`device-icon ${device.device_type}`}><DeviceIcon type={device.device_type} /></span><span>{device.name}</span></div></td>
              <td className="device-type">{device.device_type}</td>
              <td className="ip-address">{device.ip_address}</td>
              <td><span className={`status ${device.status}`}><span className="status-dot" />{device.status}</span></td>
            </tr>)}
          </tbody></table></div>}
          <div className="inventory-footer"><span>{listState === 'ready' ? `${visibleDevices.length} devices` : 'Device inventory'}</span><span>NETPULSE <span className="footer-separator">/</span> OPERATIONS</span></div>
        </section>
      </main>
      {formOpen && <DeviceForm onClose={() => setFormOpen(false)} onSuccess={(device) => { setFormOpen(false); setNotice(`${device.name} was added successfully.`); reloadInventory() }} />}
    </div>
  )
}

export default App