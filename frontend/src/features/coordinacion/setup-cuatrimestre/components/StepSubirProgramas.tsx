import { useCallback, useState } from 'react'
import { Input } from '@/shared/components/ui/input'
import { Label } from '@/shared/components/ui/label'
import { Button } from '@/shared/components/ui/button'
import { Card, CardContent } from '@/shared/components/ui/card'
import { Upload, FileText, X } from 'lucide-react'
import type { SetupState } from '@/features/coordinacion/setup-cuatrimestre/types'
import { useDropzone } from 'react-dropzone'

interface StepSubirProgramasProps {
  programas: SetupState['programas']
  onAdd: (programa: SetupState['programas'][0]) => void
}

export function StepSubirProgramas({ programas, onAdd }: StepSubirProgramasProps) {
  const [materiaId, setMateriaId] = useState('')

  const onDrop = useCallback(
    (acceptedFiles: File[]) => {
      if (!materiaId) return
      acceptedFiles.forEach((file) => {
        onAdd({ materia_id: materiaId, archivo: file })
      })
    },
    [materiaId, onAdd],
  )

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
      'application/msword': ['.doc'],
    },
    disabled: !materiaId,
  })

  return (
    <div className="space-y-6">
      <p className="text-sm text-muted-foreground">
      Vinculá los programas de estudio a cada materia del nuevo cuatrimestre.
      </p>

      <div className="space-y-2">
        <Label htmlFor="materia_id">Materia (ID)</Label>
        <Input
          id="materia_id"
          placeholder="Ingresá el ID de la materia"
          value={materiaId}
          onChange={(e) => setMateriaId(e.target.value)}
        />
      </div>

      <div
        {...getRootProps()}
        className={`cursor-pointer rounded-lg border-2 border-dashed p-8 text-center transition-colors ${
          isDragActive
            ? 'border-primary bg-primary/5'
            : 'border-muted-foreground/25 hover:border-primary/50'
        } ${!materiaId ? 'opacity-50' : ''}`}
      >
        <input {...getInputProps()} />
        <Upload className="mx-auto mb-2 h-8 w-8 text-muted-foreground" />
        {isDragActive ? (
          <p className="text-sm font-medium">Soltá el archivo aquí...</p>
        ) : (
          <p className="text-sm text-muted-foreground">
            Arrastrá y soltá el programa, o hacé clic para seleccionarlo
          </p>
        )}
        <p className="mt-1 text-xs text-muted-foreground">PDF, DOCX o DOC</p>
      </div>

      {programas.length > 0 && (
        <div className="space-y-2">
          <h4 className="text-sm font-medium">Programas subidos ({programas.length})</h4>
          {programas.map((p, i) => (
            <Card key={i}>
              <CardContent className="flex items-center justify-between p-3">
                <div className="flex items-center gap-2">
                  <FileText className="h-4 w-4 text-primary" />
                  <div>
                    <p className="text-sm font-medium">{p.archivo?.name ?? 'Programa'}</p>
                    <p className="text-xs text-muted-foreground">Materia: {p.materia_id}</p>
                  </div>
                </div>
                <Button variant="ghost" size="icon" onClick={() => {}}>
                  <X className="h-4 w-4" />
                </Button>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  )
}
