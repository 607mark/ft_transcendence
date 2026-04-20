export type TournamentSummary = {
  id: number
  name: string
  status: 'open' | 'in_progress' | 'finished'
  min_players: number
  max_players: number
  start_mode: 'manual' | 'auto'
  seed_mode: 'join_order' | 'random'
  winner_entry_id: number | null
  registered_count: number
  can_register: boolean
  can_start: boolean
  is_registered: boolean
  created_at: string
  started_at: string | null
  ended_at: string | null
}

export type TournamentEntry = {
  id: number
  user: {
    id: number
    username: string
  }
  seed: number | null
  status: 'queued' | 'assigned' | 'eliminated' | 'won'
  match_id: number | null
  created_at: string
}

export type TournamentBracketParticipant = {
  participant_id: number
  user_id: number
  username: string
  team: number
  score: number
  result: 'win' | 'loss' | null
}

export type TournamentBracketMatch = {
  id: number
  round: number
  status: string
  winner_participant_id: number | null
  participants: TournamentBracketParticipant[]
}

export type TournamentBracketRound = {
  round: number
  matches: TournamentBracketMatch[]
}

export type TournamentDetail = TournamentSummary & {
  entries: TournamentEntry[]
  bracket: TournamentBracketRound[]
}

export type TournamentCreatePayload = {
  name: string
  min_players: number
  max_players: number
  start_mode: TournamentSummary['start_mode']
  seed_mode: TournamentSummary['seed_mode']
}

export type TournamentMatchRoomResponse = {
  room_code: string
  status: 'open' | 'active' | 'finished'
  expires_in_seconds: number
  match_id: number
}

function buildAuthHeaders(token?: string) {
  if (!token) return undefined
  return {
    Authorization: `Token ${token}`
  }
}

async function parseError(response: Response, fallback: string): Promise<Error> {
  let message = fallback
  try {
    const payload = await response.json()
    if (typeof payload?.detail === 'string') {
      message = payload.detail
    }
  } catch {
    // keep fallback
  }
  return new Error(message)
}

export async function apiListTournaments(token?: string): Promise<TournamentSummary[]> {
  const response = await fetch('/api/v1/tournaments', {
    headers: buildAuthHeaders(token)
  })

  if (!response.ok) {
    throw await parseError(response, 'Could not load tournaments.')
  }

  return await response.json()
}

export async function apiGetTournament(id: number, token?: string): Promise<TournamentDetail> {
  const response = await fetch(`/api/v1/tournaments/${id}`, {
    headers: buildAuthHeaders(token)
  })

  if (!response.ok) {
    throw await parseError(response, 'Could not load tournament.')
  }

  return await response.json()
}

export async function apiRegisterTournament(id: number, token: string): Promise<void> {
  const response = await fetch(`/api/v1/tournaments/${id}/register`, {
    method: 'POST',
    headers: buildAuthHeaders(token)
  })

  if (!response.ok) {
    throw await parseError(response, 'Could not register for tournament.')
  }
}

export async function apiUnregisterTournament(id: number, token: string): Promise<void> {
  const response = await fetch(`/api/v1/tournaments/${id}/register`, {
    method: 'DELETE',
    headers: buildAuthHeaders(token)
  })

  if (!response.ok) {
    throw await parseError(response, 'Could not leave tournament.')
  }
}

export async function apiCreateTournament(payload: TournamentCreatePayload, token: string): Promise<TournamentSummary> {
  const response = await fetch('/api/v1/tournaments', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...buildAuthHeaders(token)
    },
    body: JSON.stringify(payload)
  })

  if (!response.ok) {
    throw await parseError(response, 'Could not create tournament.')
  }

  return await response.json()
}

export async function apiStartTournament(id: number, token: string): Promise<TournamentDetail> {
  const response = await fetch(`/api/v1/tournaments/${id}/start`, {
    method: 'POST',
    headers: buildAuthHeaders(token)
  })

  if (!response.ok) {
    throw await parseError(response, 'Could not start tournament.')
  }

  return await response.json()
}

export async function apiCreateTournamentMatchRoom(matchId: number, token: string): Promise<TournamentMatchRoomResponse> {
  const response = await fetch(`/api/v1/tournaments/matches/${matchId}/room`, {
    method: 'POST',
    headers: buildAuthHeaders(token)
  })

  if (!response.ok) {
    throw await parseError(response, 'Could not open tournament match room.')
  }

  return await response.json()
}
