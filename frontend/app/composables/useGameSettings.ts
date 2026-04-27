import { ref, computed } from 'vue'
import type { ComputedRef } from 'vue'
import { DEFAULT_GAME_SETTINGS, type GameCustomizationSettings } from '../../game/settings'
import { apiGetGameSettings, apiSaveGameSettings } from '@/services/game'

export function useGameSettings(authToken: ComputedRef<string>, isLoggedIn: ComputedRef<boolean>) {
  const toast = useAppToast()

  const isLoadingGameSettings = ref(false)
  const isSavingGameSettings = ref(false)
  const gameSettings = ref<GameCustomizationSettings>({ ...DEFAULT_GAME_SETTINGS })
  const savedGameSettings = ref<GameCustomizationSettings>({ ...DEFAULT_GAME_SETTINGS })

  const hasUnsavedGameSettings = computed(() =>
    JSON.stringify(gameSettings.value) !== JSON.stringify(savedGameSettings.value)
  )

  async function loadGameSettings() {
    if (!authToken.value) {
      savedGameSettings.value = { ...DEFAULT_GAME_SETTINGS }
      gameSettings.value = { ...DEFAULT_GAME_SETTINGS }
      return
    }
    isLoadingGameSettings.value = true
    try {
      const settings = await apiGetGameSettings(authToken.value)
      savedGameSettings.value = { ...settings }
      gameSettings.value = { ...settings }
    } catch (error) {
      savedGameSettings.value = { ...DEFAULT_GAME_SETTINGS }
      gameSettings.value = { ...DEFAULT_GAME_SETTINGS }
      toast.add({
        title: 'Settings unavailable',
        description: error instanceof Error ? error.message : 'Using default game settings.',
        color: 'warning',
        duration: 4000,
      })
    } finally {
      isLoadingGameSettings.value = false
    }
  }

  function resetGameSettings() {
    gameSettings.value = { ...DEFAULT_GAME_SETTINGS }
  }

  function discardGameSettings() {
    if (isLoggedIn.value) {
      gameSettings.value = { ...savedGameSettings.value }
    }
  }

  async function saveGameSettings(onSuccess?: () => void) {
    if (!authToken.value) {
      toast.add({
        title: 'Login required',
        description: 'You need to log in before saving game settings.',
        color: 'warning',
        duration: 5000,
      })
      return
    }
    isSavingGameSettings.value = true
    try {
      const saved = await apiSaveGameSettings(authToken.value, gameSettings.value)
      savedGameSettings.value = { ...saved }
      gameSettings.value = { ...saved }
      toast.add({
        title: 'Settings saved',
        description: 'Customization changes will apply to local games and newly created online rooms.',
        color: 'success',
        duration: 4000,
      })
      onSuccess?.()
    } catch (error) {
      toast.add({
        title: 'Save failed',
        description: error instanceof Error ? error.message : 'Could not save game settings.',
        color: 'error',
        duration: 6000,
      })
    } finally {
      isSavingGameSettings.value = false
    }
  }

  return {
    isLoadingGameSettings, isSavingGameSettings,
    gameSettings, hasUnsavedGameSettings,
    loadGameSettings, resetGameSettings, discardGameSettings, saveGameSettings,
  }
}
