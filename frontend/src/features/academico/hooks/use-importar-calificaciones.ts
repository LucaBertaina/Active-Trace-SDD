import { useMutation } from '@tanstack/react-query'
import {
  importarCalificaciones,
  confirmarImportacion,
} from '@/features/academico/services/academico-service'
import type { ImportConfirmPayload } from '@/features/academico/types'

export function useImportarCalificaciones(materiaId: string) {
  const uploadMutation = useMutation({
    mutationFn: (file: File) => importarCalificaciones(materiaId, file),
  })

  const confirmMutation = useMutation({
    mutationFn: (payload: ImportConfirmPayload) =>
      confirmarImportacion(materiaId, payload),
  })

  return {
    upload: uploadMutation,
    confirm: confirmMutation,
    isUploading: uploadMutation.isPending,
    isConfirming: confirmMutation.isPending,
    uploadError: uploadMutation.error,
    confirmError: confirmMutation.error,
    previewData: uploadMutation.data,
    confirmResult: confirmMutation.data,
    resetUpload: () => {
      uploadMutation.reset()
      confirmMutation.reset()
    },
  }
}

export type UseImportarCalificacionesReturn = ReturnType<
  typeof useImportarCalificaciones
>
