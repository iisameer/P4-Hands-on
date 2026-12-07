import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { CircleAlert, Plus, X } from 'lucide-react'
import { createDevice } from './api'
import type { DeviceCreate, DeviceType } from './api'

type FieldErrors = Partial<Record<'device_id' | 'name' | 'ip_address', string>>

function validIPv4(value: string) {
  const parts = value.split('.')
  return parts.length === 4 && parts.every((part) => /^(0|[1-9]\d{0,2})$/.test(part) && Number(part) <= 255)
}

export function DeviceForm({ onClose, onSuccess }: { onClose: () => void; onSuccess: (device: DeviceCreate) => void }) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [deviceId, setDeviceId] = useState('')
  const [name, setName] = useState('')
  const [deviceType, setDeviceType] = useState<DeviceType>('router')
  const [ipAddress, setIpAddress] = useState('')
  const [errors, setErrors] = useState<FieldErrors>({})
  const [serverError, setServerError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    if (dialog.current && !dialog.current.open) {
      dialog.current.showModal()
      dialog.current.querySelector<HTMLInputElement>('#device-id')?.focus()
    }
  }, [])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const device = { device_id: deviceId.trim(), name: name.trim(), device_type: deviceType, ip_address: ipAddress.trim() }
    const nextErrors: FieldErrors = {}
    if (!device.device_id) nextErrors.device_id = 'Enter a device ID.'
    if (!device.name) nextErrors.name = 'Enter a device name.'
    if (!validIPv4(device.ip_address)) nextErrors.ip_address = 'Enter a valid IPv4 address.'
    setErrors(nextErrors)
    setServerError('')
    if (Object.keys(nextErrors).length > 0) return

    setSubmitting(true)
    try {
      await createDevice(device)
      onSuccess(device)
    } catch (error) {
      setServerError(error instanceof TypeError ? 'Cannot connect to the API. Please try again.' :
        error instanceof Error ? error.message : 'Unable to register device. Please try again.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <dialog ref={dialog} className="device-dialog" aria-labelledby="device-form-title" onClose={onClose}
      onCancel={(event) => { if (submitting) event.preventDefault() }}>
      <div className="dialog-heading"><div><p className="eyebrow">DEVICE DIRECTORY</p><h2 id="device-form-title">Add device</h2></div>
        <button className="icon-button" type="button" title="Close" aria-label="Close" disabled={submitting} onClick={() => dialog.current?.close()}><X size={18} /></button></div>
      <form onSubmit={submit} noValidate>
        <div className="form-fields">
          <label htmlFor="device-id">Device ID <span>*</span></label>
          <input id="device-id" value={deviceId} onChange={(event) => setDeviceId(event.target.value)} required aria-invalid={Boolean(errors.device_id)} aria-describedby={errors.device_id ? 'device-id-error' : undefined} placeholder="e.g. RTR-106" />
          {errors.device_id && <span className="field-error" id="device-id-error">{errors.device_id}</span>}
          <label htmlFor="device-name">Device name <span>*</span></label>
          <input id="device-name" value={name} onChange={(event) => setName(event.target.value)} required aria-invalid={Boolean(errors.name)} aria-describedby={errors.name ? 'device-name-error' : undefined} placeholder="e.g. Chennai-Edge-Router" />
          {errors.name && <span className="field-error" id="device-name-error">{errors.name}</span>}
          <label htmlFor="device-type">Device type <span>*</span></label>
          <select id="device-type" value={deviceType} onChange={(event) => setDeviceType(event.target.value as DeviceType)}>
            <option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option>
          </select>
          <label htmlFor="device-ip">IP address <span>*</span></label>
          <input id="device-ip" value={ipAddress} onChange={(event) => setIpAddress(event.target.value)} required inputMode="decimal" aria-invalid={Boolean(errors.ip_address)} aria-describedby={errors.ip_address ? 'device-ip-error' : undefined} placeholder="e.g. 192.168.80.10" />
          {errors.ip_address && <span className="field-error" id="device-ip-error">{errors.ip_address}</span>}
        </div>
        {serverError && <div className="form-error" role="alert"><CircleAlert size={17} /><span>{serverError}</span></div>}
        <div className="dialog-actions"><button className="secondary-button" type="button" disabled={submitting} onClick={() => dialog.current?.close()}>Cancel</button>
          <button className="primary-button" type="submit" disabled={submitting}><Plus size={16} />{submitting ? 'Adding...' : 'Add device'}</button></div>
      </form>
    </dialog>
  )
}