export type DeviceType = 'router' | 'switch' | 'server'
export type DeviceStatus = 'online' | 'offline'

export type Device = {
  device_id: string
  name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
}

export type DeviceCreate = Omit<Device, 'status'>

export type DeviceFilters = {
  search: string
  status: DeviceStatus | ''
  deviceType: DeviceType | ''
}

export async function getDevices(filters: DeviceFilters, signal: AbortSignal): Promise<Device[]> {
  const query = new URLSearchParams()
  if (filters.search.trim()) query.set('search', filters.search.trim())
  if (filters.status) query.set('status', filters.status)
  if (filters.deviceType) query.set('device_type', filters.deviceType)
  const suffix = query.toString()
  const response = await fetch(`/devices${suffix ? `?${suffix}` : ''}`, { signal })
  if (!response.ok) throw new Error('Unable to load devices')
  return response.json() as Promise<Device[]>
}

export async function createDevice(device: DeviceCreate): Promise<Device> {
  const response = await fetch('/devices', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(device),
  })
  if (!response.ok) {
    const body: { detail?: string | { loc?: (string | number)[]; msg?: string }[] } = await response.json().catch(() => ({}))
    const message = typeof body.detail === 'string'
      ? body.detail
      : Array.isArray(body.detail)
        ? body.detail.map((issue) => `${issue.loc?.at(-1) ?? 'Field'}: ${issue.msg ?? 'Invalid value'}`).join('; ')
        : 'Unable to register device. Please try again.'
    throw new Error(message)
  }
  return response.json() as Promise<Device>
}