import { useEffect, useState } from 'react'
import { Activity, ArrowDownRight, ArrowUpRight, CircleAlert, CircleCheck, Database, Network, RefreshCw, Router, Server, Waypoints } from 'lucide-react'
import './App.css'

type Device = {
  device_id: string
  name: string
  device_type: 'router' | 'switch' | 'server'
  ip_address: string
  status: 'online' | 'offline'
}

type LoadState = 'loading' | 'ready' | 'error'

function DeviceIcon({ type }: { type: Device['device_type'] }) {
  if (type === 'router') return <Router size={17} />
  if (type === 'server') return <Server size={17} />
  return <Waypoints size={17} />
}

function App() {
  const [devices, setDevices] = useState<Device[]>([])
  const [state, setState] = useState<LoadState>('loading')
  const [refresh, setRefresh] = useState(0)
  const [updatedAt, setUpdatedAt] = useState<Date | null>(null)

  useEffect(() => {
    const controller = new AbortController()

    async function loadDevices() {
      setState('loading')
      try {
        const response = await fetch('/devices', { signal: controller.signal })
        if (!response.ok) throw new Error('Unable to load devices')
        const result: Device[] = await response.json()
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

  const online = devices.filter((device) => device.status === 'online').length
  const offline = devices.filter((device) => device.status === 'offline').length
  const value = (count: number) => state === 'ready' ? count : '--'
  const connection = state === 'ready' ? 'Connected' : state === 'error' ? 'Unavailable' : 'Connecting'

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
          <button className="refresh-button" type="button" title="Refresh inventory" aria-label="Refresh inventory" onClick={() => setRefresh((current) => current + 1)} disabled={state === 'loading'}>
            <RefreshCw size={17} className={state === 'loading' ? 'spinning' : ''} />
          </button>
        </div>

        <section className="metrics" aria-label="Device summary" aria-live="polite">
          <article className="metric metric-total"><div className="metric-top"><span>Total devices</span><span className="metric-icon"><Network size={17} /></span></div><div className="metric-value">{value(devices.length)}</div><div className="metric-caption"><Database size={13} /> Registered inventory</div></article>
          <article className="metric metric-online"><div className="metric-top"><span>Online devices</span><span className="metric-icon"><CircleCheck size={17} /></span></div><div className="metric-value">{value(online)}</div><div className="metric-caption"><ArrowUpRight size={14} /> Online status</div></article>
          <article className="metric metric-offline"><div className="metric-top"><span>Offline devices</span><span className="metric-icon"><CircleAlert size={17} /></span></div><div className="metric-value">{value(offline)}</div><div className="metric-caption"><ArrowDownRight size={14} /> Offline status</div></article>
        </section>

        <section className="inventory" aria-labelledby="inventory-title">
          <div className="inventory-heading">
            <div><div className="section-label"><span className="section-marker" />DEVICE DIRECTORY</div><h2 id="inventory-title">All devices <span className="count">{state === 'ready' ? devices.length : '--'}</span></h2></div>
            <div className="updated">{updatedAt && state === 'ready' ? `Updated ${updatedAt.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}` : connection}</div>
          </div>
          {state === 'loading' && <div className="state-message" role="status">Loading devices...</div>}
          {state === 'error' && <div className="state-message error-message" role="alert"><CircleAlert size={19} /><div><strong>Unable to load devices</strong><span>Check the API connection and try again.</span></div><button type="button" onClick={() => setRefresh((current) => current + 1)}>Retry</button></div>}
          {state === 'ready' && devices.length === 0 && <div className="state-message"><Network size={19} /><span>No devices found.</span></div>}
          {state === 'ready' && devices.length > 0 && <div className="table-scroll"><table><thead><tr><th scope="col">DEVICE ID</th><th scope="col">NAME</th><th scope="col">TYPE</th><th scope="col">IP ADDRESS</th><th scope="col">STATUS</th></tr></thead><tbody>
            {devices.map((device) => <tr key={device.device_id}>
              <td className="device-id">{device.device_id}</td>
              <td><div className="device-name"><span className={`device-icon ${device.device_type}`}><DeviceIcon type={device.device_type} /></span><span>{device.name}</span></div></td>
              <td className="device-type">{device.device_type}</td>
              <td className="ip-address">{device.ip_address}</td>
              <td><span className={`status ${device.status}`}><span className="status-dot" />{device.status}</span></td>
            </tr>)}
          </tbody></table></div>}
          <div className="inventory-footer"><span>{state === 'ready' ? `${devices.length} devices` : 'Device inventory'}</span><span>NETPULSE <span className="footer-separator">/</span> OPERATIONS</span></div>
        </section>
      </main>
    </div>
  )
}

export default App