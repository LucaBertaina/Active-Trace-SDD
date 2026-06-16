import { useReducer, useCallback } from 'react'
import { setupReducer, initialState, STEPS } from '@/features/coordinacion/setup-cuatrimestre/types'

export function useSetupCuatrimestre() {
  const [state, dispatch] = useReducer(setupReducer, initialState)

  const goToStep = useCallback((step: number) => {
    dispatch({ type: 'SET_STEP', payload: step })
  }, [])

  const nextStep = useCallback(() => {
    dispatch({ type: 'NEXT_STEP' })
  }, [])

  const prevStep = useCallback(() => {
    dispatch({ type: 'PREV_STEP' })
  }, [])

  const reset = useCallback(() => {
    dispatch({ type: 'RESET' })
  }, [])

  const totalSteps = STEPS.length
  const currentStep = state.currentStep
  const progress = ((currentStep - 1) / (totalSteps - 1)) * 100

  return {
    state,
    dispatch,
    currentStep,
    totalSteps,
    progress,
    goToStep,
    nextStep,
    prevStep,
    reset,
  }
}
