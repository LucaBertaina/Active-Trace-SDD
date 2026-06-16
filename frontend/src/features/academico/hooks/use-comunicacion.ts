import { useState, useCallback } from 'react'
import { useQuery, useMutation } from '@tanstack/react-query'
import {
  previewComunicacion,
  enviarComunicacion,
  fetchTracking,
} from '@/features/academico/services/academico-service'
import type {
  ComunicacionEnvio,
  TrackingEstado,
} from '@/features/academico/types'

export function useComunicacion(_materiaId: string) {
  const [trackingId, setTrackingId] = useState<string | null>(null)
  const [trackingStartTime, setTrackingStartTime] = useState<number | null>(
    null,
  )

  const previewMutation = useMutation({
    mutationFn: (data: ComunicacionEnvio) => previewComunicacion(data),
  })

  const sendMutation = useMutation({
    mutationFn: (data: ComunicacionEnvio) => enviarComunicacion(data),
    onSuccess: (result) => {
      setTrackingId(result.id)
      setTrackingStartTime(Date.now())
    },
  })

  const shouldPoll = trackingId !== null

  const trackingQuery = useQuery<TrackingEstado>({
    queryKey: ['tracking', trackingId],
    queryFn: () => fetchTracking(trackingId!),
    enabled: shouldPoll,
    refetchInterval: (query) => {
      if (!query.state.data) return 5000

      const allDone = query.state.data.items.every(
        (item) => item.estado === 'OK' || item.estado === 'Failed',
      )
      const hasTimedOut =
        trackingStartTime !== null &&
        Date.now() - trackingStartTime > 120_000

      if (allDone || hasTimedOut) {
        return false
      }
      return 5000
    },
  })

  const stopTracking = useCallback(() => {
    setTrackingId(null)
    setTrackingStartTime(null)
  }, [])

  return {
    preview: previewMutation.mutateAsync,
    send: sendMutation.mutateAsync,
    tracking: trackingQuery.data,
    isTracking: shouldPoll,
    trackingId,
    stopTracking,
    isSending: sendMutation.isPending,
    sendError: sendMutation.error,
    isPreviewing: previewMutation.isPending,
    previewData: previewMutation.data,
    previewError: previewMutation.error,
  }
}
