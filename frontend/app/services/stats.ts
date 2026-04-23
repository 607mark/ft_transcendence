export type StatsMode = 'all' | 'online' | 'tournament'

export type LeaderboardEntry = {
  user_id: number
  username: string
  wins: number
  losses: number
  win_rate: number
  last_match_at: string | null
}

export type LeaderboardResponse = {
  mode: StatsMode
  count: number
  results: LeaderboardEntry[]
}

export type MatchHistoryEntry = {
  match_id: number
  ended_at: string | null
  mode: Exclude<StatsMode, 'all'>
  result: 'win' | 'loss' | 'draw' | null
  my_score: number
  opponent_score: number | null
  opponent: {
    user_id: number
    username: string
  } | null
}

export type MatchHistoryResponse = {
  mode: StatsMode
  count: number
  results: MatchHistoryEntry[]
}

export type StatsSummaryAchievement = {
  key: string
  label: string
  description: string
  unlocked: boolean
}

export type StatsSummaryResponse = {
  wins: number
  losses: number
  total_matches: number
  online_matches: number
  tournament_matches: number
  progress: {
    current: number
    target: number
  }
  achievements: StatsSummaryAchievement[]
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

export async function apiGetLeaderboard(mode: StatsMode = 'all', limit = 10): Promise<LeaderboardResponse> {
  const response = await fetch(`/api/v1/stats/leaderboard?mode=${mode}&limit=${limit}`)

  if (!response.ok) {
    throw await parseError(response, 'Could not load leaderboard.')
  }

  return await response.json()
}

export async function apiGetMatchHistory(mode: StatsMode = 'all', limit = 10, token?: string): Promise<MatchHistoryResponse> {
  const response = await fetch(`/api/v1/stats/history?mode=${mode}&limit=${limit}`, {
    headers: buildAuthHeaders(token)
  })

  if (!response.ok) {
    throw await parseError(response, 'Could not load match history.')
  }

  return await response.json()
}

export async function apiGetStatsSummary(token?: string): Promise<StatsSummaryResponse> {
  const response = await fetch('/api/v1/stats/summary', {
    headers: buildAuthHeaders(token)
  })

  if (!response.ok) {
    throw await parseError(response, 'Could not load achievements and progression.')
  }

  return await response.json()
}
