import { useQuery, useMutation } from '@tanstack/react-query'
import {
  importarEntregas,
  fetchEntregasSinCorregir,
} from '@/features/academico/services/academico-service'
import type { EntregaSinCorregir } from '@/features/academico/types'

export function useEntregasSinCorregir(materiaId: string) {
  const query = useQuery<EntregaSinCorregir[]>({
    queryKey: ['entregas', materiaId],
    queryFn: () => fetchEntregasSinCorregir(materiaId),
  })

  const uploadMutation = useMutation({
    mutationFn: (file: File) => importarEntregas(materiaId, file),
    onSuccess: () => {
      query.refetch()
    },
  })

  return {
    entregas: query.data,
    isLoading: query.isLoading,
    isError: query.isError,
    error: query.error,
    refetch: query.refetch,
    upload: uploadMutation.mutateAsync,
    isUploading: uploadMutation.isPending,
    uploadError: uploadMutation.error,
  }
}
