import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  fetchUmbral,
  actualizarUmbral,
} from '@/features/academico/services/academico-service'
import type { Umbral } from '@/features/academico/types'

export function useUmbral(materiaId: string) {
  const queryClient = useQueryClient()

  const query = useQuery<Umbral>({
    queryKey: ['umbral', materiaId],
    queryFn: () => fetchUmbral(materiaId),
    placeholderData: { porcentaje: 60 },
  })

  const mutation = useMutation({
    mutationFn: (data: Umbral) => actualizarUmbral(materiaId, data),
    onSuccess: () => {
      // Invalidate analysis queries so they recalculate with new threshold
      queryClient.invalidateQueries({ queryKey: ['analisis', materiaId] })
    },
  })

  return {
    umbral: query.data,
    isLoading: query.isLoading,
    isError: query.isError,
    error: query.error,
    refetch: query.refetch,
    saveUmbral: mutation.mutateAsync,
    isSaving: mutation.isPending,
    saveError: mutation.error,
  }
}
