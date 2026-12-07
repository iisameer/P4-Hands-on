import { useEffect, useState } from 'react'
import { Activity, CircleAlert } from 'lucide-react'
import { getAnalytics } from './api'
import type { DeviceAnalytics } from './api'

type AnalyticsState = 'loading' | 'ready' | 'error'

export function Analytics({ refresh, onRetry }: { refresh: number; onRetry: () => void }) {
  const [data, setData] = useState<DeviceAnalytics | null>(null)
  const [state, setState] = useState<AnalyticsState>('loading')

  useEffect(() => {
    const controller = new AbortController()
    async function load() {
      setState('loading')
      try {
        setData(await getAnalytics(controller.signal))
        setState('ready')
      } catch {
        if (!controller.signal.aborted) setState('error')
      }
    }
    void load()
    return () => controller.abort()
  }, [refresh])

  return (
    <section className="analytics" aria-labelledby="analytics-title">
      <div className="analytics-heading"><div><div className="section-label"><span className="section-marker" />NETWORK INSIGHTS</div><h2 id="analytics-title">Device analytics</h2></div><span className="analytics-source"><Activity size={14} /> LIVE DATA</span></div>
      {state === 'loading' && <div className="analytics-state" role="status">Loading analytics...</div>}
      {state === 'error' && <div className="analytics-state analytics-error" role="alert"><CircleAlert size={18} /><span>Unable to load analytics.</span><button type="button" onClick={onRetry}>Retry</button></div>}
      {state === 'ready' && data && <>
        <div className="analytics-grid">
          <section className="distribution" aria-labelledby="distribution-title">
            <div className="analytics-subheading"><div><h3 id="distribution-title">Device distribution</h3><span>By type and status</span></div><div className="bar-legend"><span><i className="legend-online" />Online</span><span><i className="legend-offline" />Offline</span></div></div>
            {data.devices_by_type.length === 0 ? <p className="analytics-empty">No devices to display.</p> : <div className="distribution-rows">
              {data.devices_by_type.map((group) => <div className="distribution-row" key={group.device_type}>
                <div className="distribution-label"><strong>{group.device_type}</strong><span>{group.total} total</span></div>
                <div className="stacked-bar" role="img" aria-label={`${group.device_type}: ${group.online} online, ${group.offline} offline`}><span className="bar-online" style={{ width: `${group.total ? group.online / group.total * 100 : 0}%` }} /><span className="bar-offline" style={{ width: `${group.total ? group.offline / group.total * 100 : 0}%` }} /></div>
                <div className="bar-values"><span>{group.online} online</span><span>{group.offline} offline</span></div>
              </div>)}
            </div>}
          </section>
          <section className="alert-summary" aria-labelledby="alert-title">
            <div className="analytics-subheading"><div><h3 id="alert-title">Alert analytics</h3><span>Current alert records</span></div></div>
            <div className="alert-totals"><div><span>Total alerts</span><strong>{data.total_alerts}</strong></div><div><span>Repeated-alert devices</span><strong>{data.repeated_alert_devices.length}</strong></div></div>
            <div className="repeated-heading">REPEATED ALERTS</div>
            {data.repeated_alert_devices.length === 0 ? <p className="analytics-empty">No repeated-alert devices.</p> : <div className="repeated-list" role="table" aria-label="Repeated-alert devices">
              <div className="repeated-row repeated-header" role="row"><span role="columnheader">DEVICE</span><span role="columnheader">ALERTS</span></div>
              {data.repeated_alert_devices.map((device) => <div className="repeated-row" role="row" key={device.device_id}><span role="cell"><strong>{device.name}</strong><small>{device.device_id}</small></span><span role="cell" className="alert-count">{device.alert_count}</span></div>)}
            </div>}
          </section>
        </div>
        <div className="latest-header"><h3>Latest alerts</h3><span>Most recent per device</span></div>
        {data.latest_alerts.length === 0 ? <p className="analytics-empty latest-empty">No alerts recorded.</p> : <div className="latest-grid">{data.latest_alerts.map((alert) => <article className="latest-item" key={alert.alert_id}>
          <div className="latest-item-top"><span className="latest-icon"><CircleAlert size={15} /></span><time dateTime={alert.timestamp}>{new Date(alert.timestamp).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })}</time></div>
          <strong>{alert.name ?? 'Unregistered device'}</strong><small>{alert.device_id}</small><p>{alert.message}</p>
        </article>)}</div>}
      </>}
    </section>
  )
}