export type PublicUserProfile = {
  id: number
  username: string
  display_name: string | null
  bio: string | null
  avatar_url: string | null
  last_seen_at: string | null
  is_online: boolean | null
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

export async function apiGetPublicUserProfile(userId: number): Promise<PublicUserProfile> {
  const response = await fetch(`/api/v1/users/${userId}`)

  if (!response.ok) {
    throw await parseError(response, 'Could not load user profile.')
  }

  return await response.json()
}

export async function apiSearchUsers(
  query: string,
  token: string,
  limit = 10,
): Promise<PublicUserProfile[]> {
  const params = new URLSearchParams({
    q: query,
    limit: String(limit),
  })

  const response = await fetch(`/api/v1/users/search?${params.toString()}`, {
    headers: {
      Authorization: `Token ${token}`,
    },
  })

  if (!response.ok) {
    throw await parseError(response, 'Could not search users.')
  }

  return await response.json()
}
