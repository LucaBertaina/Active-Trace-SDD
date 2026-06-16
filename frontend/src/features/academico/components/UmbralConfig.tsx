import { useState, useEffect } from 'react'
import { Slider } from '@/shared/components/ui/slider'
import { Button } from '@/shared/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/shared/components/ui/card'
import { Spinner } from '@/shared/components/Spinner'
import { AlertCircle, Save } from 'lucide-react'
import { useUmbral } from '@/features/academico/hooks'

interface UmbralConfigProps {
  materiaId: string
}

export function UmbralConfig({ materiaId }: UmbralConfigProps) {
  const { umbral, isLoading, isError, error, refetch, saveUmbral, isSaving } =
    useUmbral(materiaId)

  const [value, setValue] = useState<number>(60)
  const [isDirty, setIsDirty] = useState(false)
  const [saveSuccess, setSaveSuccess] = useState(false)

  useEffect(() => {
    if (umbral) {
      setValue(umbral.porcentaje)
      setIsDirty(false)
    }
  }, [umbral])

  const handleValueChange = (newValue: number[]) => {
    setValue(newValue[0]!)
    setIsDirty(newValue[0] !== umbral?.porcentaje)
    setSaveSuccess(false)
  }

  const handleSave = async () => {
    try {
      await saveUmbral({ porcentaje: value })
      setIsDirty(false)
      setSaveSuccess(true)
      setTimeout(() => setSaveSuccess(false), 3000)
    } catch {
      // Error handled by hook
    }
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Spinner size="md" />
      </div>
    )
  }

  if (isError) {
    return (
      <Card>
        <CardContent className="flex flex-col items-center gap-3 py-8 text-center">
          <AlertCircle className="h-8 w-8 text-destructive" />
          <div>
            <p className="text-sm font-medium">
              No se pudo cargar la configuración de umbral
            </p>
            <p className="text-xs text-muted-foreground">
              {(error as Error)?.message}
            </p>
          </div>
          <Button variant="outline" onClick={() => refetch()}>
            Reintentar
          </Button>
        </CardContent>
      </Card>
    )
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">Umbral de aprobación</CardTitle>
      </CardHeader>
      <CardContent className="space-y-6">
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <span className="text-sm text-muted-foreground">
              Porcentaje mínimo para aprobar
            </span>
            <span className="text-3xl font-bold">{value}%</span>
          </div>

          <Slider
            value={[value]}
            onValueChange={handleValueChange}
            min={0}
            max={100}
            step={1}
            className="py-4"
          />

          <div className="flex justify-between text-xs text-muted-foreground">
            <span>0%</span>
            <span>50%</span>
            <span>100%</span>
          </div>
        </div>

        {saveSuccess && (
          <div className="rounded-md bg-green-50 p-3 text-sm text-green-700 dark:bg-green-950 dark:text-green-300">
            Umbral guardado correctamente
          </div>
        )}

        {error && (
          <div className="flex items-center gap-2 rounded-md bg-destructive/10 p-3 text-sm text-destructive">
            <AlertCircle className="h-4 w-4 shrink-0" />
            Error al guardar el umbral:{' '}
            {(error as Error)?.message || 'Error desconocido'}
          </div>
        )}

        <div className="flex justify-end">
          <Button onClick={handleSave} disabled={!isDirty || isSaving}>
            {isSaving ? (
              <>
                <Spinner size="sm" className="mr-2" />
                Guardando...
              </>
            ) : (
              <>
                <Save className="mr-2 h-4 w-4" />
                Guardar
              </>
            )}
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}
