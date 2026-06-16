import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/components/ui/card'
import { ClonarForm, type ClonarFormValues } from '@/features/coordinacion/equipos/components/ClonarForm'
import { useClonarEquipo } from '@/features/coordinacion/equipos/hooks/useEquipos'
import { toast } from 'sonner'

const MOCK_MATERIAS = [
  { id: 'mat-1', nombre: 'Matemática I' },
  { id: 'mat-2', nombre: 'Programación II' },
]
const MOCK_CARRERAS = ['Ing. en Sistemas', 'Lic. en Administración']
const MOCK_COHORTES = ['2024', '2025']

export default function ClonarPage() {
  const navigate = useNavigate()
  const clonarMutation = useClonarEquipo()
  const [warning, setWarning] = useState<string | null>(null)

  const handleSubmit = async (data: ClonarFormValues) => {
    try {
      const result = await clonarMutation.mutateAsync(data)
      toast.success(`${result.cantidad} asignaciones clonadas correctamente`)
      navigate('/coordinacion/equipos?tab=asignaciones')
    } catch {
      setWarning('La cohorte destino ya tiene asignaciones. ¿Deseas sobrescribirlas?')
    }
  }

  return (
    <div className="mx-auto max-w-xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Clonar Equipo</h1>
        <p className="text-sm text-muted-foreground">
          Duplicá asignaciones de un período a otro
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Clonación de equipo docente</CardTitle>
          <CardDescription>
            Seleccioná el equipo origen y destino para clonar las asignaciones
          </CardDescription>
        </CardHeader>
        <CardContent>
          <ClonarForm
            materias={MOCK_MATERIAS}
            carreras={MOCK_CARRERAS}
            cohortes={MOCK_COHORTES}
            onSubmit={handleSubmit}
            isSubmitting={clonarMutation.isPending}
            error={null}
            warning={warning}
            onConfirmWarning={() => setWarning(null)}
          />
        </CardContent>
      </Card>
    </div>
  )
}
