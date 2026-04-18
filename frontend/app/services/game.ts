import { settingsFromApi, type GameCustomizationSettings } from '../../game/settings'

export type CreateRoomResult = {
  roomCode: string
  created: boolean
  expiresInSeconds: number
}

export async function apiGetGameSettings(token: string): Promise<GameCustomizationSettings> {
  const response = await fetch('/api/v1/game/settings', {
    headers: {
      Authorization: `Token ${token}`
    }
  })

  if (!response.ok) {
    let message = 'Could not load game settings.'
    try {
      const payload = await response.json()
      if (typeof payload?.detail === 'string') {
        message = payload.detail
      }
    } catch {
      // ignore JSON parsing errors and keep generic message
    }
    throw new Error(message)
  }

  return settingsFromApi(await response.json())
}

export async function apiCreateGameRoom(token: string): Promise<CreateRoomResult> {
  const response = await fetch('/api/v1/game/rooms', {
    method: 'POST',
    headers: {
      Authorization: `Token ${token}`
    }
  })

  if (!response.ok) {
    let message = 'Could not create room.'
    try {
      const payload = await response.json()
      if (typeof payload?.detail === 'string') {
        message = payload.detail
      }
    } catch {
      // ignore JSON parsing errors and keep generic message
    }
    throw new Error(message)
  }

  const payload = await response.json()
  return {
    roomCode: payload.room_code,
    created: response.status === 201,
    expiresInSeconds: payload.expires_in_seconds
  }
}
