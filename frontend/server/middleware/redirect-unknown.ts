import { defineEventHandler, getRequestURL, sendRedirect } from 'h3'

const internalBackendOrigin = process.env.INTERNAL_BACKEND_ORIGIN?.replace(/\/$/, '') ?? ''

const knownExactRoutes = new Set([
  '/',
  '/chat',
  '/friends',
  '/game',
  '/how-to-play',
  '/leaderboard',
  '/login',
  '/privacy',
  '/profile',
  '/signup',
  '/terms',
  '/tournaments'
])

const passthroughPrefixes = [
  '/_nuxt/',
  '/__nuxt_content/',
  '/api/',
  '/media/',
  '/static/',
  '/ws/'
]

const publicAssetPattern = /\.[a-z0-9]+$/i

const dynamicRouteChecks = [
  {
    prefix: '/chat/',
    backendPath: (id: string) => `/api/v1/users/${id}`
  },
  {
    prefix: '/users/',
    backendPath: (id: string) => `/api/v1/users/${id}`
  },
  {
    prefix: '/tournaments/',
    backendPath: (id: string) => `/api/v1/tournaments/${id}`
  }
]

function getSinglePositiveId(pathname: string, prefix: string): string | null {
  const rest = pathname.slice(prefix.length)
  const segments = rest.split('/').filter(Boolean)

  if (segments.length !== 1 || !/^[1-9]\d*$/.test(segments[0])) {
    return null
  }

  return segments[0]
}

async function backendResourceExists(path: string): Promise<boolean | null> {
  if (!internalBackendOrigin) {
    return null
  }

  try {
    const response = await fetch(`${internalBackendOrigin}${path}`, {
      headers: {
        Accept: 'application/json'
      }
    })

    if (response.status === 404) {
      return false
    }

    if (response.ok) {
      return true
    }
  } catch {
    // If the internal backend cannot be reached, do not turn every dynamic
    // route into a redirect. The app-level fetch/error handling can take over.
  }

  return null
}

export default defineEventHandler(async (event) => {
  const { pathname } = getRequestURL(event)

  if (
    knownExactRoutes.has(pathname) ||
    passthroughPrefixes.some((prefix) => pathname.startsWith(prefix)) ||
    publicAssetPattern.test(pathname)
  ) {
    return
  }

  const dynamicCheck = dynamicRouteChecks.find((item) => pathname.startsWith(item.prefix))
  if (dynamicCheck) {
    const id = getSinglePositiveId(pathname, dynamicCheck.prefix)
    if (!id) {
      return sendRedirect(event, '/', 302)
    }

    const exists = await backendResourceExists(dynamicCheck.backendPath(id))
    if (exists === false) {
      return sendRedirect(event, '/', 302)
    }

    return
  }

  return sendRedirect(event, '/', 302)
})
