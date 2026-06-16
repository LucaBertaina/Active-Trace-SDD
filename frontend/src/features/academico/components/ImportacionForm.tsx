import { useState, useCallback } from 'react'
import { useDropzone } from 'react-dropzone'
import { Upload, FileSpreadsheet, AlertCircle, CheckCircle2 } from 'lucide-react'
import { Button } from '@/shared/components/ui/button'
import { Card, CardContent } from '@/shared/components/ui/card'
import { Badge } from '@/shared/components/ui/badge'
import { Checkbox } from '@/shared/components/ui/checkbox'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/shared/components/ui/table'
import { Spinner } from '@/shared/components/Spinner'
import { useImportarCalificaciones } from '@/features/academico/hooks'
import type { ActividadPreview } from '@/features/academico/types'

const ACCEPTED_TYPES = {
  'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': [
    '.xlsx',
  ],
  'text/csv': ['.csv'],
  'application/vnd.ms-excel': ['.xls'],
}

interface ImportacionFormProps {
  materiaId: string
}

export function ImportacionForm({ materiaId }: ImportacionFormProps) {
  const {
    upload,
    confirm,
    isUploading,
    isConfirming,
    uploadError,
    previewData,
    confirmResult,
    resetUpload,
  } = useImportarCalificaciones(materiaId)

  const [selectedActivities, setSelectedActivities] = useState<Set<string>>(
    new Set(),
  )
  const [fileRejection, setFileRejection] = useState<string | null>(null)

  const onDrop = useCallback(
    (acceptedFiles: File[]) => {
      setFileRejection(null)
      if (acceptedFiles.length > 0) {
        setSelectedActivities(new Set())
        upload.mutate(acceptedFiles[0]!)
      }
    },
    [upload],
  )

  const onDropRejected = useCallback(() => {
    setFileRejection(
      `Formato no soportado. Usá archivos .xlsx o .csv`,
    )
  }, [])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    onDropRejected,
    accept: ACCEPTED_TYPES,
    maxFiles: 1,
    multiple: false,
  })

  const toggleActivity = (id: string) => {
    setSelectedActivities((prev) => {
      const next = new Set(prev)
      if (next.has(id)) {
        next.delete(id)
      } else {
        next.add(id)
      }
      return next
    })
  }

  const toggleAll = () => {
    if (!previewData?.actividades) return
    if (selectedActivities.size === previewData.actividades.length) {
      setSelectedActivities(new Set())
    } else {
      setSelectedActivities(
        new Set(previewData.actividades.map((a) => a.id)),
      )
    }
  }

  const handleConfirm = async () => {
    if (selectedActivities.size === 0) return
    await confirm.mutateAsync({
      actividad_ids: Array.from(selectedActivities),
    })
  }

  const hasData = previewData?.actividades && previewData.actividades.length > 0

  // Reset state after successful confirmation
  const handleReset = () => {
    resetUpload()
    setSelectedActivities(new Set())
    setFileRejection(null)
  }

  if (confirmResult) {
    return (
      <Card>
        <CardContent className="flex flex-col items-center gap-4 py-8 text-center">
          <CheckCircle2 className="h-12 w-12 text-green-500" />
          <div>
            <h3 className="text-lg font-semibold">Importación completada</h3>
            <p className="text-sm text-muted-foreground">
              {confirmResult.calificaciones_importadas} calificaciones
              importadas de {confirmResult.actividades_importadas} actividades
            </p>
          </div>
          <Button variant="outline" onClick={handleReset}>
            Importar otro archivo
          </Button>
        </CardContent>
      </Card>
    )
  }

  return (
    <div className="space-y-4">
      {/* Dropzone */}
      <div
        {...getRootProps()}
        className={`flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed p-8 transition-colors ${
          isDragActive
            ? 'border-primary bg-primary/5'
            : 'border-muted-foreground/25 hover:border-muted-foreground/50'
        }`}
      >
        <input {...getInputProps()} />
        {isUploading ? (
          <div className="flex flex-col items-center gap-2">
            <Spinner size="md" />
            <p className="text-sm text-muted-foreground">Subiendo archivo...</p>
          </div>
        ) : (
          <>
            <Upload className="mb-2 h-8 w-8 text-muted-foreground" />
            <p className="text-sm font-medium">
              {isDragActive
                ? 'Soltá el archivo aquí'
                : 'Arrastrá un archivo o hacé clic para seleccionar'}
            </p>
            <p className="text-xs text-muted-foreground">.xlsx o .csv</p>
          </>
        )}
      </div>

      {fileRejection && (
        <div className="flex items-center gap-2 rounded-md bg-destructive/10 p-3 text-sm text-destructive">
          <AlertCircle className="h-4 w-4 shrink-0" />
          {fileRejection}
        </div>
      )}

      {uploadError && (
        <div className="flex items-center gap-2 rounded-md bg-destructive/10 p-3 text-sm text-destructive">
          <AlertCircle className="h-4 w-4 shrink-0" />
          {(uploadError as Error).message || 'Error al importar el archivo'}
        </div>
      )}

      {confirm.isError && (
        <div className="flex items-center gap-2 rounded-md bg-destructive/10 p-3 text-sm text-destructive">
          <AlertCircle className="h-4 w-4 shrink-0" />
          {(confirm.error as Error).message ||
            'Error al confirmar la importación'}
        </div>
      )}

      {/* Preview */}
      {hasData && (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <FileSpreadsheet className="h-5 w-5 text-muted-foreground" />
              <h3 className="font-medium">Actividades detectadas</h3>
              <Badge variant="secondary">
                {previewData!.actividades.length} actividades
              </Badge>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-sm text-muted-foreground">
                {selectedActivities.size} seleccionadas
              </span>
              <Button variant="ghost" size="sm" onClick={toggleAll}>
                {selectedActivities.size === previewData!.actividades.length
                  ? 'Deseleccionar todas'
                  : 'Seleccionar todas'}
              </Button>
            </div>
          </div>

          <div className="rounded-md border">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead className="w-12">
                    <Checkbox
                      checked={
                        previewData!.actividades.length > 0 &&
                        selectedActivities.size ===
                          previewData!.actividades.length
                      }
                      onCheckedChange={toggleAll}
                      aria-label="Seleccionar todas"
                    />
                  </TableHead>
                  <TableHead>Actividad</TableHead>
                  <TableHead>Fecha</TableHead>
                  <TableHead className="text-right">
                    Calificaciones
                  </TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {previewData!.actividades.map((act: ActividadPreview) => (
                  <TableRow key={act.id}>
                    <TableCell>
                      <Checkbox
                        checked={selectedActivities.has(act.id)}
                        onCheckedChange={() => toggleActivity(act.id)}
                        aria-label={`Seleccionar ${act.nombre}`}
                      />
                    </TableCell>
                    <TableCell className="font-medium">
                      {act.nombre}
                    </TableCell>
                    <TableCell>{act.fecha}</TableCell>
                    <TableCell className="text-right">
                      {act.cantidad_calificaciones}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>

          {confirm.isError && (
            <div className="flex items-center gap-2 rounded-md bg-destructive/10 p-3 text-sm text-destructive">
              <AlertCircle className="h-4 w-4 shrink-0" />
              {(confirm.error as Error).message ||
                'Error al confirmar la importación'}
            </div>
          )}

          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={handleReset}>
              Cancelar
            </Button>
            <Button
              onClick={handleConfirm}
              disabled={selectedActivities.size === 0 || isConfirming}
            >
              {isConfirming ? (
                <>
                  <Spinner size="sm" className="mr-2" />
                  Confirmando...
                </>
              ) : selectedActivities.size === 0 ? (
                'Seleccioná al menos una actividad'
              ) : (
                `Confirmar importación (${selectedActivities.size})`
              )}
            </Button>
          </div>
        </div>
      )}
    </div>
  )
}
