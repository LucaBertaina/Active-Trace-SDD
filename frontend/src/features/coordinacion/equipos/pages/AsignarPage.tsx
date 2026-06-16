import { useSearchParams, useNavigate } from 'react-router-dom'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/shared/components/ui/tabs'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/components/ui/card'
import { AsignarForm, type AsignarFormValues } from '@/features/coordinacion/equipos/components/AsignarForm'
import { AsignarMasivaForm, type AsignarMasivaFormValues } from '@/features/coordinacion/equipos/components/AsignarMasivaForm'
import { useAsignarDocente, useAsignarMasiva } from '@/features/coordinacion/equipos/hooks/useEquipos'
import { useUsuariosDocentes } from '@/features/coordinacion/equipos/hooks/useUsuariosDocentes'
import { toast } from 'sonner'

const MOCK_MATERIAS = [
  { id: 'mat-1', nombre: 'Matemática I' },
  { id: 'mat-2', nombre: 'Programación II' },
]

const MOCK_CARRERAS = ['Ing. en Sistemas', 'Lic. en Administración']
const MOCK_COHORTES = ['2024', '2025']

export default function AsignarPage() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const activeTab = searchParams.get('tab') ?? 'individual'

  const { data: docentes } = useUsuariosDocentes()
  const asignarMutation = useAsignarDocente()
  const masivaMutation = useAsignarMasiva()

  const handleAsignarIndividual = async (data: AsignarFormValues) => {
    try {
      await asignarMutation.mutateAsync(data)
      toast.success('Asignación creada correctamente')
      navigate('/coordinacion/equipos?tab=asignaciones')
    } catch {
      toast.error('Error al crear asignación')
    }
  }

  const handleAsignarMasiva = async (data: AsignarMasivaFormValues & { docente_ids: string[] }) => {
    try {
      const result = await masivaMutation.mutateAsync(data)
      const msg = `${result.cantidad} asignaciones creadas`
      if (result.conflictos?.length) {
        toast.warning(`${msg}. ${result.conflictos.length} conflictos detectados.`)
      } else {
        toast.success(msg)
      }
      navigate('/coordinacion/equipos?tab=asignaciones')
    } catch {
      toast.error('Error en asignación masiva')
    }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Asignar Docentes</h1>
        <p className="text-sm text-muted-foreground">
          Asigná docentes a materias, carreras y cohortes
        </p>
      </div>

      <Tabs value={activeTab} onValueChange={(t) => navigate(`?tab=${t}`, { replace: true })}>
        <TabsList>
          <TabsTrigger value="individual">Asignación individual</TabsTrigger>
          <TabsTrigger value="masiva">Asignación masiva</TabsTrigger>
        </TabsList>

        <TabsContent value="individual" className="mt-4">
          <Card>
            <CardHeader>
              <CardTitle>Asignación Individual</CardTitle>
              <CardDescription>
                Asigná un docente a una materia × carrera × cohorte
              </CardDescription>
            </CardHeader>
            <CardContent>
              <AsignarForm
                docentes={docentes?.map((d) => ({ id: d.id, nombre: d.nombre, apellido: d.apellido })) ?? []}
                materias={MOCK_MATERIAS}
                carreras={MOCK_CARRERAS}
                cohortes={MOCK_COHORTES}
                onSubmit={handleAsignarIndividual}
                isSubmitting={asignarMutation.isPending}
              />
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="masiva" className="mt-4">
          <Card>
            <CardHeader>
              <CardTitle>Asignación Masiva</CardTitle>
              <CardDescription>
                Seleccioná múltiples docentes y asignalos en bloque
              </CardDescription>
            </CardHeader>
            <CardContent>
              <AsignarMasivaForm
                docentes={docentes?.map((d) => ({ id: d.id, nombre: d.nombre, apellido: d.apellido })) ?? []}
                materias={MOCK_MATERIAS}
                carreras={MOCK_CARRERAS}
                cohortes={MOCK_COHORTES}
                onSubmit={handleAsignarMasiva}
                isSubmitting={masivaMutation.isPending}
              />
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}
