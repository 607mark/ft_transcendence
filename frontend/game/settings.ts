export type GameSettingsApiPayload = {
  ball_speed: number
  paddle_speed: number
  background_color: string
  center_line_color: string
  paddle_color: string
  ball_color: string
}

export type GameCustomizationSettings = {
  ballSpeed: number
  paddleSpeed: number
  backgroundColor: string
  centerLineColor: string
  paddleColor: string
  ballColor: string
}

export const DEFAULT_GAME_SETTINGS: GameCustomizationSettings = {
  ballSpeed: 300,
  paddleSpeed: 400,
  backgroundColor: '#0a0a0f',
  centerLineColor: '#1a1a2e',
  paddleColor: '#e0e0f0',
  ballColor: '#ffffff'
}

export function settingsFromApi(
  payload: Partial<GameSettingsApiPayload> | null | undefined
): GameCustomizationSettings {
  return {
    ballSpeed: payload?.ball_speed ?? DEFAULT_GAME_SETTINGS.ballSpeed,
    paddleSpeed: payload?.paddle_speed ?? DEFAULT_GAME_SETTINGS.paddleSpeed,
    backgroundColor: payload?.background_color ?? DEFAULT_GAME_SETTINGS.backgroundColor,
    centerLineColor: payload?.center_line_color ?? DEFAULT_GAME_SETTINGS.centerLineColor,
    paddleColor: payload?.paddle_color ?? DEFAULT_GAME_SETTINGS.paddleColor,
    ballColor: payload?.ball_color ?? DEFAULT_GAME_SETTINGS.ballColor
  }
}
