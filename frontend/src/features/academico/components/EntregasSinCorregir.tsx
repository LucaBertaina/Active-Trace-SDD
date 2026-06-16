import { useState, useCallback } from 'react'
import { useDropzone } from 'react-dropzone'
import { Upload, Download, AlertCircle, FileSpreadsheet } from 'lucide-react'
import { Button } from '@/shared/components/ui/button'
import { Card, CardContent } from '@/shared/components/ui/card'
import { Badge } from '@/shared/components/ui/badge'
import { Spinner } from '@/shared/components/Spinner'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/shared/components/ui/table'
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/shared/components/ui/tooltip'
import { useEntregasSinCorregir } from '@/features/academico/hooks'
import { getExportEntregasUrl } from '@/features/academico/services/academico-service'

const ACCEPTED_TYPES = {
  'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': [
    '.xlsx',
  ],
  'text/csv': ['.csv'],
}

interface EntregasSinCorregirProps {
  materiaId: string
}

export function EntregasSinCorregir({ materiaId }: EntregasSinCorregirProps) {
  const { entregas, isLoading, isError, error, upload, isUploading } =
    useEntregasSinCorregir(materiaId)

  const [uploadSuccess, setUploadSuccess] = useState(false)

  const onDrop = useCallback(
    async (acceptedFiles: File[]) => {
      if (acceptedFiles.length > 0) {
        try {
          await upload(acceptedFiles[0]!)
          setUploadSuccess(true)
          setTimeout(() => setUploadSuccess(false), 3000)
        } catch {
          // Error handled by hook
        }
      }
    },
    [upload],
  )

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: ACCEPTED_TYPES,
    maxFiles: 1,
    multiple: false,
  })

  const handleExport = () => {
    const url = getExportEntregasUrl(materiaId)
    window.open(url, '_blank')
  }

  return (
    <div className="space-y-4">
      {/* Upload section */}
      <div
        {...getRootProps()}
        className={`flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed p-6 transition-colors ${
          isDragActive
            ? 'border-primary bg-primary/5'
            : 'border-muted-foreground/25 hover:border-muted-foreground/50'
        }`}
      >
        <input {...getInputProps()} />
        {isUploading ? (
          <div className="flex flex-col items-center gap-2">
            <Spinner size="md" />
            <p className="text-sm text-muted-foreground">Subiendo reporte...</p>
          </div>
        ) : (
          <>
            <Upload className="mb-2 h-6 w-6 text-muted-foreground" />
            <p className="text-sm font-medium">
              {isDragActive
                ? 'Soltá el archivo aquí'
                : 'Subir reporte de entregas'}
            </p>
            <p className="text-xs text-muted-foreground">
              .xlsx o .csv con el reporte de completitud
            </p>
          </>
        )}
      </div>

      {uploadSuccess && (
        <div className="rounded-md bg-green-50 p-3 text-sm text-green-700 dark:bg-green-950 dark:text-green-300">
          Reporte importado correctamente
        </div>
      )}

      {isError && (
        <div className="flex items-center gap-2 rounded-md bg-destructive/10 p-3 text-sm text-destructive">
          <AlertCircle className="h-4 w-4 shrink-0" />
          {(error as Error)?.message || 'Error al cargar entregas'}
        </div>
      )}

      {/* Table section */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <FileSpreadsheet className="h-5 w-5 text-muted-foreground" />
            <h3 className="font-medium">Entregas sin corregir</h3>
            {entregas && entregas.length > 0 && (
              <Badge variant="warning">{entregas.length} pendientes</Badge>
            )}
          </div>
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger asChild>
                <span>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={handleExport}
                    disabled={!entregas || entregas.length === 0}
                  >
                    <Download className="mr-2 h-4 w-4" />
                    Exportar
                  </Button>
                </span>
              </TooltipTrigger>
              {(!entregas || entregas.length === 0) && (
                <TooltipContent>
                  <p>No hay datos para exportar</p>
                </TooltipContent>
              )}
            </Tooltip>
          </TooltipProvider>
        </div>

        {isLoading ? (
          <div className="flex justify-center py-8">
            <Spinner size="md" />
          </div>
        ) : !entregas || entregas.length === 0 ? (
          <Card>
            <CardContent className="py-8 text-center">
              <Badge variant="success" className="mb-2">
                Sin entregas pendientes
              </Badge>
              <p className="text-sm text-muted-foreground">
                No hay entregas sin corregir. Subí un reporte para obtener datos
              </p>
            </CardContent>
          </Card>
        ) : (
          <div className="rounded-md border">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Alumno</TableHead>
                  <TableHead>Actividad</TableHead>
                  <TableHead>Fecha de entrega</TableHead>
                  <TableHead>Días sin corregir</TableHead>
                  <TableHead>Estado</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {entregas.map((entrega, idx) => (
                  <TableRow key={idx}>
                    <TableCell className="font-medium">
                      {entrega.alumno_nombre}
                    </TableCell>
                    <TableCell>{entrega.actividad_nombre}</TableCell>
                    <TableCell>{entrega.fecha_entrega}</TableCell>
                    <TableCell>
                      <Badge
                        variant={
                          entrega.dias_sin_corregir > 7
                            ? 'destructive'
                            : entrega.dias_sin_corregir > 3
                              ? 'warning'
                              : 'secondary'
                        }
                      >
                        {entrega.dias_sin_corregir} días
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <Badge variant="warning">Pendiente</Badge>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        )}
      </div>
    </div>
  )
}
