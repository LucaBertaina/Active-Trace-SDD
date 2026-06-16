import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/shared/components/ui/tabs'
import { Button } from '@/shared/components/ui/button'
import { Download, Plus } from 'lucide-react'
import { MisEquiposTable } from '@/features/coordinacion/equipos/components/MisEquiposTable'
import { UsuariosTable } from '@/features/coordinacion/equipos/components/UsuariosTable'
import { AsignacionesTable } from '@/features/coordinacion/equipos/components/AsignacionesTable'
import { useMisEquipos, useExportarEquipos } from '@/features/coordinacion/equipos/hooks/useEquipos'
import { useUsuariosDocentes, useToggleUsuarioActivo } from '@/features/coordinacion/equipos/hooks/useUsuariosDocentes'
import { useAsignaciones } from '@/features/coordinacion/equipos/hooks/useAsignaciones'
import { ConfirmDialog } from '@/shared/components/ui/ConfirmDialog'
import { toast } from 'sonner'
import type { UsuarioDocente, EquipoAsignacion } from '@/features/coordinacion/equipos/types'

export default function EquiposDashboardPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const activeTab = searchParams.get('tab') ?? 'mis-equipos'

  const [_editUsuario, setEditUsuario] = useState<UsuarioDocente | null>(null)
  const [_deleteAsignacion, setDeleteAsignacion] = useState<EquipoAsignacion | null>(null)
  const [toggleUsuario, setToggleUsuario] = useState<UsuarioDocente | null>(null)

  const { data: misEquipos, isLoading: loadingEquipos, error: errorEquipos, refetch: refetchEquipos } = useMisEquipos()
  const { data: usuarios, isLoading: loadingUsuarios, error: errorUsuarios, refetch: refetchUsuarios } = useUsuariosDocentes()
  const { data: asignaciones, isLoading: loadingAsignaciones, error: errorAsignaciones, refetch: refetchAsignaciones } = useAsignaciones()
  const exportMutation = useExportarEquipos()
  const toggleActivoMutation = useToggleUsuarioActivo()

  const handleTabChange = (tab: string) => {
    setSearchParams({ tab })
  }

  const handleToggleActivo = async () => {
    if (!toggleUsuario) return
    try {
      await toggleActivoMutation.mutateAsync({
        id: toggleUsuario.id,
        activo: !toggleUsuario.activo,
      })
      toast.success(`Usuario ${toggleUsuario.activo ? 'desactivado' : 'activado'} correctamente`)
      setToggleUsuario(null)
    } catch {
      toast.error('Error al cambiar estado del usuario')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Equipos Docentes</h1>
          <p className="text-sm text-muted-foreground">
            Gestioná equipos, usuarios y asignaciones
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" onClick={() => exportMutation.mutate(undefined)}>
            <Download className="mr-2 h-4 w-4" />
            Exportar
          </Button>
          <Button>
            <Plus className="mr-2 h-4 w-4" />
            Nueva asignación
          </Button>
        </div>
      </div>

      <Tabs value={activeTab} onValueChange={handleTabChange}>
        <TabsList>
          <TabsTrigger value="mis-equipos">Mis Equipos</TabsTrigger>
          <TabsTrigger value="usuarios">Admin Usuarios</TabsTrigger>
          <TabsTrigger value="asignaciones">Asignaciones</TabsTrigger>
        </TabsList>

        <TabsContent value="mis-equipos" className="mt-4">
          <MisEquiposTable
            data={misEquipos ?? []}
            isLoading={loadingEquipos}
            error={errorEquipos ? 'Error al cargar equipos' : null}
            onRetry={refetchEquipos}
          />
        </TabsContent>

        <TabsContent value="usuarios" className="mt-4">
          <UsuariosTable
            data={usuarios ?? []}
            isLoading={loadingUsuarios}
            error={errorUsuarios ? 'Error al cargar usuarios' : null}
            onRetry={refetchUsuarios}
            onEdit={setEditUsuario}
            onToggleActivo={setToggleUsuario}
          />
        </TabsContent>

        <TabsContent value="asignaciones" className="mt-4">
          <AsignacionesTable
            data={asignaciones ?? []}
            isLoading={loadingAsignaciones}
            error={errorAsignaciones ? 'Error al cargar asignaciones' : null}
            onRetry={refetchAsignaciones}
            onEditVigencia={() => {}}
            onDelete={setDeleteAsignacion}
          />
        </TabsContent>
      </Tabs>

      <ConfirmDialog
        open={!!toggleUsuario}
        onOpenChange={() => setToggleUsuario(null)}
        title={toggleUsuario?.activo ? 'Desactivar usuario' : 'Activar usuario'}
        description={`¿Estás seguro de ${toggleUsuario?.activo ? 'desactivar' : 'activar'} a ${toggleUsuario?.apellido}, ${toggleUsuario?.nombre}?`}
        confirmLabel={toggleUsuario?.activo ? 'Desactivar' : 'Activar'}
        variant="destructive"
        onConfirm={handleToggleActivo}
        isLoading={toggleActivoMutation.isPending}
      />
    </div>
  )
}
