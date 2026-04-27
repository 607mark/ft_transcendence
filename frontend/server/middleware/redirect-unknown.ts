import { defineEventHandler, getRequestURL, sendRedirect } from 'h3'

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

const knownRoutePrefixes = [
  '/chat/',
  '/tournaments/',
  '/users/'
]

const passthroughPrefixes = [
  '/_nuxt/',
  '/__nuxt_content/',
  '/api/',
  '/media/',
  '/static/',
  '/ws/'
]

const publicAssetPattern = /\.[a-z0-9]+$/i

export default defineEventHandler((event) => {
  const { pathname } = getRequestURL(event)

  if (
    knownExactRoutes.has(pathname) ||
    knownRoutePrefixes.some((prefix) => pathname.startsWith(prefix)) ||
    passthroughPrefixes.some((prefix) => pathname.startsWith(prefix)) ||
    publicAssetPattern.test(pathname)
  ) {
    return
  }

  return sendRedirect(event, '/', 302)
})
