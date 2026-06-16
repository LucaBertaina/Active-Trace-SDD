import { useState, useCallback } from 'react'
import { useDropzone } from 'react-dropzone'
import { Button } from '@/shared/components/ui/button'
import { Upload, FileSpreadsheet, Loader2, CheckCircle } from 'lucide-react'
import { cn } from '@/lib/utils'

interface ImportAlumnosFormProps {
  convocatoriaId: string
  onImport: (file: File) => Promise<void>
  isSubmitting?: boolean
}

export function ImportAlumnosForm({
  convocatoriaId: _convocatoriaId,
  onImport,
  isSubmitting,
}: ImportAlumnosFormProps) {
  const [file, setFile] = useState<File | null>(null)

  const onDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles.length > 0) {
      setFile(acceptedFiles[0]!)
    }
  }, [])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': [
        '.xlsx',
      ],
      'application/vnd.ms-excel': ['.xls'],
      'text/csv': ['.csv'],
    },
    maxFiles: 1,
  })

  const handleImport = async () => {
    if (!file) return
    await onImport(file)
    setFile(null)
  }

  return (
    <div className="space-y-4">
      <div
        {...getRootProps()}
        className={cn(
          'flex cursor-pointer flex-col items-center gap-3 rounded-lg border-2 border-dashed p-8 text-center transition-colors',
          isDragActive
            ? 'border-primary bg-primary/5'
            : 'border-muted-foreground/25 hover:border-muted-foreground/50',
        )}
      >
        <input {...getInputProps()} />
        {file ? (
          <>
            <FileSpreadsheet className="h-10 w-10 text-green-600" />
            <div>
              <p className="text-sm font-medium">{file.name}</p>
              <p className="text-xs text-muted-foreground">
                {(file.size / 1024).toFixed(1)} KB
              </p>
            </div>
          </>
        ) : (
          <>
            <Upload className="h-10 w-10 text-muted-foreground/50" />
            <div>
              <p className="text-sm font-medium">
                {isDragActive
                  ? 'Soltá el archivo aquí'
                  : 'Arrastrá un archivo o hacé clic'}
              </p>
              <p className="text-xs text-muted-foreground">
                XLSX, XLS o CSV
              </p>
            </div>
          </>
        )}
      </div>

      {file && (
        <div className="flex items-center justify-between rounded-md border p-3">
          <div className="flex items-center gap-2">
            <CheckCircle className="h-4 w-4 text-green-600" />
            <span className="text-sm">{file.name}</span>
          </div>
          <Button
            size="sm"
            onClick={handleImport}
            disabled={isSubmitting}
          >
            {isSubmitting && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
            Importar
          </Button>
        </div>
      )}
    </div>
  )
}
