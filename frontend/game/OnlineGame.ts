import { useRuntimeConfig } from '#imports'
import type { GameState } from './GameEngine'
import { Renderer } from './renderer'
import { CANVAS_HEIGHT, CANVAS_WIDTH } from './physics'
import { DEFAULT_GAME_SETTINGS, settingsFromApi, type GameSettingsApiPayload } from './settings'

const TICK_MS = 1000 / 60
const DEFAULT_RECONNECT_GRACE_MS = 10_000
const RECONNECT_RETRY_MS = 1_000

const UP_KEYS = new Set(['w', 'W', 'ArrowUp'])
const DOWN_KEYS = new Set(['s', 'S', 'ArrowDown'])
const PREVENT_KEYS = new Set(['ArrowUp', 'ArrowDown'])

type ConnectResumePayload = {
  last_tick: number
  player_number: 1 | 2
}

type OutboundEvent =
  | { type: 'connect'; token: string; resume: ConnectResumePayload | null }
  | { type: 'input'; action: 'paddle_up' | 'paddle_down' | 'paddle_stop' }
  | { type: 'leave' }

type JoinEvent = {
  type: 'join'
  player_number: 1 | 2
  connected_players: number
  room_status: 'waiting' | 'ready' | 'playing'
  resumed: boolean
  settings: GameSettingsApiPayload
  player_names: Record<string, string>
}

type DisconnectEvent = {
  type: 'disconnect'
  player_number: 1 | 2
  reason: 'socket_closed' | 'leave'
}

type ErrorEvent = {
  type: 'error'
  code: string
  message: string
}

type ScoreEvent = {
  type: 'score'
  scorer: 1 | 2
  score: [number, number]
  next_serve: 1 | 2
}

type MatchEndEvent = {
  type: 'match_end'
  winner: 1 | 2
  final_score: [number, number]
  reason: 'score' | 'left_match' | 'disconnect_timeout'
}

type StateEvent = GameState & {
  type: 'state'
  player_names?: Record<string, string>
}

type InboundEvent =
  | JoinEvent
  | DisconnectEvent
  | ErrorEvent
  | ScoreEvent
  | MatchEndEvent
  | StateEvent

export type OnlineConnectionState =
  | 'connecting'
  | 'waiting'
  | 'ready'
  | 'playing'
  | 'disconnected'
  | 'finished'
  | 'error'

export type OnlineGameSnapshot = {
  connectionState: OnlineConnectionState
  roomId: string
  playerNumber: 1 | 2 | null
  connectedPlayers: number
  resumed: boolean
  gameState: GameState | null
  score: [number, number]
  errorCode: string | null
  errorMessage: string | null
  infoMessage: string | null
  matchEndReason: 'score' | 'left_match' | 'disconnect_timeout' | null
}

type OnlineGameOptions = {
  canvas: HTMLCanvasElement
  roomId: string
  token: string
  onUpdate?: (snapshot: OnlineGameSnapshot) => void
  reconnectGraceMs?: number
}

function getFriendlyErrorMessage(code: string, fallback: string): string {
  switch (code) {
    case 'CONNECTION_FAILED':
      return 'Could not connect to the match.'
    case 'DISCONNECT_TIMEOUT':
      return 'The reconnect window expired.'
    case 'ROOM_CLOSED':
      return 'This match is already over.'
    case 'ROOM_FULL':
      return 'This match is already full.'
    case 'ROOM_NOT_FOUND':
      return 'Room code does not exist.'
    case 'DUPLICATE_CONNECTION':
      return 'This match is already open in another tab.'
    case 'INVALID_RESUME':
      return 'This match could not be restored from this page.'
    case 'ROOM_FORBIDDEN':
      return 'You are not allowed to join this match.'
    case 'AUTH_REQUIRED':
      return 'Log in to join this match.'
    case 'AUTH_INVALID':
      return 'Your session expired. Log in again.'
    default:
      return fallback
  }
}

const EMPTY_STATE: GameState = {
  tick: 0,
  status: 'waiting',
  winner: null,
  score: [0, 0],
  countdownRemaining: null,
  ball: {
    x: CANVAS_WIDTH / 2,
    y: CANVAS_HEIGHT / 2,
    prevX: CANVAS_WIDTH / 2,
    prevY: CANVAS_HEIGHT / 2,
    radius: 8
  },
  paddles: [
    {
      id: 1,
      x: 20,
      y: CANVAS_HEIGHT / 2 - 40,
      prevY: CANVAS_HEIGHT / 2 - 40,
      width: 12,
      height: 80
    },
    {
      id: 2,
      x: CANVAS_WIDTH - 32,
      y: CANVAS_HEIGHT / 2 - 40,
      prevY: CANVAS_HEIGHT / 2 - 40,
      width: 12,
      height: 80
    }
  ]
}

export class OnlineGame {
  private readonly renderer: Renderer
  private readonly roomId: string
  private readonly token: string
  private readonly reconnectGraceMs: number
  private readonly onUpdate?: (snapshot: OnlineGameSnapshot) => void

  private socket: WebSocket | null = null
  private running = false
  private joined = false
  private intentionalClose = false
  private shouldAttemptResume = false
  private renderRafId = 0
  private reconnectTimerId: number | null = null
  private reconnectDeadlineAt: number | null = null
  private settings = DEFAULT_GAME_SETTINGS

  private connectionState: OnlineConnectionState = 'connecting'
  private connectedPlayers = 0
  private playerNumber: 1 | 2 | null = null
  private resumed = false
  private gameState: GameState | null = null
  private score: [number, number] = [0, 0]
  private lastTick = -1
  private lastStateReceivedAt = 0
  private errorCode: string | null = null
  private errorMessage: string | null = null
  private infoMessage: string | null = null
  private matchEndReason: 'score' | 'left_match' | 'disconnect_timeout' | null = null
  private activeInput: 'paddle_up' | 'paddle_down' | 'paddle_stop' = 'paddle_stop'
  private readonly keys = new Set<string>()

  private readonly onKeyDown: (event: KeyboardEvent) => void
  private readonly onKeyUp: (event: KeyboardEvent) => void
  private readonly renderFrame: (timestamp: number) => void

  constructor(options: OnlineGameOptions) {
    this.renderer = new Renderer(options.canvas, this.settings)
    this.roomId = options.roomId
    this.token = options.token
    this.reconnectGraceMs = options.reconnectGraceMs ?? DEFAULT_RECONNECT_GRACE_MS
    this.onUpdate = options.onUpdate

    this.onKeyDown = this.handleKeyDown.bind(this)
    this.onKeyUp = this.handleKeyUp.bind(this)
    this.renderFrame = this.renderLoop.bind(this)
  }

  start(): void {
    if (this.running) return

    this.running = true
    window.addEventListener('keydown', this.onKeyDown)
    window.addEventListener('keyup', this.onKeyUp)
    this.renderRafId = window.requestAnimationFrame(this.renderFrame)
    this.openSocket(null)
    this.emitUpdate()
  }

  stop(): void {
    this.running = false
    this.intentionalClose = true
    this.shouldAttemptResume = false
    this.clearReconnectTimer()
    window.cancelAnimationFrame(this.renderRafId)
    window.removeEventListener('keydown', this.onKeyDown)
    window.removeEventListener('keyup', this.onKeyUp)
    this.keys.clear()

    if (this.socket?.readyState === WebSocket.OPEN && this.joined && this.connectionState !== 'finished') {
      this.send({ type: 'leave' })
    }

    this.detachSocket()
  }

  private buildSnapshot(): OnlineGameSnapshot {
    return {
      connectionState: this.connectionState,
      roomId: this.roomId,
      playerNumber: this.playerNumber,
      connectedPlayers: this.connectedPlayers,
      resumed: this.resumed,
      gameState: this.gameState,
      score: [...this.score] as [number, number],
      errorCode: this.errorCode,
      errorMessage: this.errorMessage,
      infoMessage: this.infoMessage,
      matchEndReason: this.matchEndReason
    }
  }

  private emitUpdate(): void {
    this.onUpdate?.(this.buildSnapshot())
  }

  private buildWebSocketUrl(): string {
    const room = encodeURIComponent(this.roomId)

    // Vercel rewrites proxy /api and /media, but they cannot proxy WebSockets,
    // so the socket has to address the backend origin directly in production.
    // Falls back to same-origin for the nginx/docker-compose setup.
    const backendOrigin = useRuntimeConfig().public.backendOrigin
    if (backendOrigin) {
      const url = new URL(backendOrigin)
      const protocol = url.protocol === 'https:' ? 'wss:' : 'ws:'
      return `${protocol}//${url.host}/ws/game/${room}/`
    }

    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    return `${protocol}//${window.location.host}/ws/game/${room}/`
  }

  private openSocket(resume: ConnectResumePayload | null): void {
    this.detachSocket()

    this.connectionState = this.joined && resume ? 'connecting' : 'connecting'
    this.errorCode = null
    this.errorMessage = null
    this.infoMessage = null
    this.emitUpdate()

    const socket = new WebSocket(this.buildWebSocketUrl())
    this.socket = socket

    socket.onopen = () => {
      this.send({
        type: 'connect',
        token: this.token,
        resume
      })
    }

    socket.onmessage = (event: MessageEvent<string>) => {
      this.handleSocketMessage(event.data)
    }

    socket.onclose = () => {
      if (this.socket !== socket) return
      this.socket = null
      if (!this.running || this.intentionalClose || this.connectionState === 'finished') return

      if (this.joined && this.playerNumber !== null) {
        if (this.reconnectDeadlineAt === null) {
          this.reconnectDeadlineAt = Date.now() + this.reconnectGraceMs
        }
        this.connectionState = 'disconnected'
        this.shouldAttemptResume = true
        this.emitUpdate()
        this.scheduleReconnect()
      }
    }

    socket.onerror = () => {
      if (!this.running) return
      if (!this.joined || this.playerNumber === null) {
        this.connectionState = 'error'
        this.errorCode = 'CONNECTION_FAILED'
        this.errorMessage = getFriendlyErrorMessage('CONNECTION_FAILED', 'WebSocket connection failed.')
        this.shouldAttemptResume = false
        this.clearReconnectTimer()
      } else if (!this.errorMessage) {
        this.errorMessage = 'Could not connect to the match.'
      }
      this.emitUpdate()
    }
  }

  private detachSocket(): void {
    if (this.socket === null) return
    this.socket.onopen = null
    this.socket.onmessage = null
    this.socket.onclose = null
    this.socket.onerror = null
    this.socket.close()
    this.socket = null
  }

  private send(payload: OutboundEvent): void {
    if (this.socket?.readyState !== WebSocket.OPEN) return
    this.socket.send(JSON.stringify(payload))
  }

  private handleSocketMessage(rawPayload: string): void {
    let payload: InboundEvent
    try {
      payload = JSON.parse(rawPayload) as InboundEvent
    } catch {
      this.connectionState = 'error'
      this.errorCode = 'INVALID_JSON'
      this.errorMessage = 'The match server sent an invalid response.'
      this.shouldAttemptResume = false
      this.emitUpdate()
      return
    }

    switch (payload.type) {
      case 'join':
        this.handleJoin(payload)
        break
      case 'state':
        this.handleState(payload)
        break
      case 'score':
        this.score = [...payload.score] as [number, number]
        this.emitUpdate()
        break
      case 'disconnect':
        this.handleDisconnect(payload)
        break
      case 'match_end':
        this.handleMatchEnd(payload)
        break
      case 'error':
        this.handleError(payload)
        break
    }
  }

  private handleJoin(payload: JoinEvent): void {
    this.joined = true
    this.playerNumber = payload.player_number
    this.connectedPlayers = payload.connected_players
    this.resumed = payload.resumed
    this.settings = settingsFromApi(payload.settings)
    this.renderer.setSettings(this.settings)
    this.applyPlayerNames(payload.player_names)
    this.shouldAttemptResume = false
    this.reconnectDeadlineAt = null
    this.clearReconnectTimer()
    this.infoMessage = null

    if (payload.room_status === 'waiting') {
      this.connectionState = 'waiting'
    } else if (payload.room_status === 'ready') {
      this.connectionState = 'ready'
    } else {
      this.connectionState = 'playing'
    }

    this.emitUpdate()
  }

  private handleState(payload: StateEvent): void {
    if (payload.tick <= this.lastTick) return

    const { type: _type, player_names, ...state } = payload
    this.gameState = state
    this.lastTick = state.tick
    this.lastStateReceivedAt = performance.now()
    this.score = [...state.score] as [number, number]
    this.applyPlayerNames(player_names)

    if (state.status === 'finished') {
      this.connectionState = 'finished'
    } else if (state.status === 'waiting') {
      this.connectionState = 'waiting'
    } else {
      this.connectedPlayers = Math.max(this.connectedPlayers, 2)
      this.connectionState = 'playing'
    }

    this.emitUpdate()
  }

  private applyPlayerNames(playerNames?: Record<string, string>): void {
    if (!playerNames) return

    this.renderer.setPlayerNames({
      1: playerNames['1'] ?? 'Player 1',
      2: playerNames['2'] ?? 'Player 2',
    })
  }

  private handleDisconnect(payload: DisconnectEvent): void {
    if (this.connectionState === 'finished' || this.matchEndReason !== null || this.gameState?.status === 'finished') {
      this.infoMessage = payload.reason === 'leave'
        ? 'Opponent left the room.'
        : 'Opponent disconnected after the match ended.'
      this.emitUpdate()
      return
    }

    if (payload.reason === 'socket_closed') {
      this.connectionState = 'disconnected'
      this.errorCode = null
      this.errorMessage = 'Opponent disconnected. Waiting for them to come back.'
      this.reconnectDeadlineAt = Date.now() + this.reconnectGraceMs
      this.shouldAttemptResume = true
    }
    this.emitUpdate()
  }

  private handleMatchEnd(payload: MatchEndEvent): void {
    this.connectionState = 'finished'
    this.matchEndReason = payload.reason
    this.score = [...payload.final_score] as [number, number]
    this.shouldAttemptResume = false
    this.reconnectDeadlineAt = null
    this.clearReconnectTimer()
    this.infoMessage = null

    if (this.gameState !== null) {
      this.gameState = {
        ...this.gameState,
        status: 'finished',
        winner: payload.winner,
        score: [...payload.final_score] as [number, number]
      }
    }

    this.emitUpdate()
  }

  private handleError(payload: ErrorEvent): void {
    this.connectionState = 'error'
    this.errorCode = payload.code
    this.errorMessage = getFriendlyErrorMessage(payload.code, payload.message)
    this.infoMessage = null
    this.shouldAttemptResume = false
    this.emitUpdate()
  }

  private handleKeyDown(event: KeyboardEvent): void {
    if (!this.running) return
    if (!UP_KEYS.has(event.key) && !DOWN_KEYS.has(event.key)) return
    if (PREVENT_KEYS.has(event.key)) {
      event.preventDefault()
    }
    this.keys.add(event.key)
    this.syncInput()
  }

  private handleKeyUp(event: KeyboardEvent): void {
    if (!this.running) return
    if (!UP_KEYS.has(event.key) && !DOWN_KEYS.has(event.key)) return
    this.keys.delete(event.key)
    this.syncInput()
  }

  public setVirtualKey(key: string, isDown: boolean): void {
    if (!this.running) return
    if (isDown) this.keys.add(key)
    else this.keys.delete(key)
    this.syncInput()
  }

  private buildInputAction(): 'paddle_up' | 'paddle_down' | 'paddle_stop' {
    const hasUp = [...this.keys].some(key => UP_KEYS.has(key))
    const hasDown = [...this.keys].some(key => DOWN_KEYS.has(key))

    if (hasUp) return 'paddle_up'
    if (hasDown) return 'paddle_down'
    return 'paddle_stop'
  }

  private syncInput(): void {
    const nextAction = this.buildInputAction()
    if (nextAction === this.activeInput) return

    this.activeInput = nextAction
    if (!this.joined || this.connectionState === 'disconnected' || this.connectionState === 'finished' || this.connectionState === 'error') {
      return
    }

    this.send({
      type: 'input',
      action: nextAction
    })
  }

  private scheduleReconnect(): void {
    if (!this.shouldAttemptResume || this.playerNumber === null) return
    if (this.reconnectDeadlineAt !== null && Date.now() >= this.reconnectDeadlineAt) {
      this.handleReconnectTimeout()
      return
    }
    if (this.reconnectTimerId !== null) return

    this.reconnectTimerId = window.setTimeout(() => {
      this.reconnectTimerId = null
      if (!this.running || !this.shouldAttemptResume || this.playerNumber === null) return
      if (this.reconnectDeadlineAt !== null && Date.now() >= this.reconnectDeadlineAt) {
        this.handleReconnectTimeout()
        return
      }

      this.openSocket({
        last_tick: Math.max(this.lastTick, 0),
        player_number: this.playerNumber
      })
    }, RECONNECT_RETRY_MS)
  }

  private clearReconnectTimer(): void {
    if (this.reconnectTimerId === null) return
    window.clearTimeout(this.reconnectTimerId)
    this.reconnectTimerId = null
  }

  private handleReconnectTimeout(): void {
    this.connectionState = 'error'
    this.errorCode = 'DISCONNECT_TIMEOUT'
    this.errorMessage = getFriendlyErrorMessage('DISCONNECT_TIMEOUT', 'Reconnect window expired.')
    this.shouldAttemptResume = false
    this.reconnectDeadlineAt = null
    this.clearReconnectTimer()
    this.emitUpdate()
  }

  private renderLoop(timestamp: number): void {
    if (!this.running) return

    const state = this.gameState ?? EMPTY_STATE
    const shouldInterpolate = this.gameState !== null && state.status === 'playing'
    const alpha = shouldInterpolate
      ? Math.max(0, Math.min(1, (timestamp - this.lastStateReceivedAt) / TICK_MS))
      : 1

    this.renderer.render(state, alpha)
    this.renderRafId = window.requestAnimationFrame(this.renderFrame)
  }
}
