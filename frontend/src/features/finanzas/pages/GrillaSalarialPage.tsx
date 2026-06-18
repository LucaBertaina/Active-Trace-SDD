import { useState } from 'react'
import { Button } from '@/shared/components/ui/button'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/shared/components/ui/table'
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from '@/shared/components/ui/dialog'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/shared/components/ui/tabs'
import { StatusBadge } from '@/shared/components/ui/StatusBadge'
import { Spinner } from '@/shared/components/Spinner'
import { ConfirmDialog } from '@/shared/components/ui/ConfirmDialog'
import { SalarioBaseForm } from '@/features/finanzas/components/SalarioBaseForm'
import { SalarioPlusForm } from '@/features/finanzas/components/SalarioPlusForm'
import {
  useSalariosBase,
  useCrearSalarioBase,
  useActualizarSalarioBase,
  useEliminarSalarioBase,
  useSalariosPlus,
  useCrearSalarioPlus,
  useActualizarSalarioPlus,
  useEliminarSalarioPlus,
} from '@/features/finanzas/hooks/useGrillaSalarial'
import { toast } from 'sonner'
import { Plus, Pencil, Trash2 } from 'lucide-react'
import type { SalarioBase, SalarioPlus, SalarioBaseFormData, SalarioPlusFormData } from '@/features/finanzas/types'

export default function GrillaSalarialPage() {
  const [activeTab, setActiveTab] = useState('base')

  // Base state
  const [baseDialogOpen, setBaseDialogOpen] = useState(false)
  const [editingBase, setEditingBase] = useState<SalarioBase | null>(null)
  const [deleteBase, setDeleteBase] = useState<SalarioBase | null>(null)

  // Plus state
  const [plusDialogOpen, setPlusDialogOpen] = useState(false)
  const [editingPlus, setEditingPlus] = useState<SalarioPlus | null>(null)
  const [deletePlus, setDeletePlus] = useState<SalarioPlus | null>(null)

  const { data: bases, isLoading: loadingBases, error: errorBases, refetch: refetchBases } = useSalariosBase()
  const { data: plus, isLoading: loadingPlus, error: errorPlus, refetch: refetchPlus } = useSalariosPlus()

  const crearBaseMutation = useCrearSalarioBase()
  const actualizarBaseMutation = useActualizarSalarioBase()
  const eliminarBaseMutation = useEliminarSalarioBase()

  const crearPlusMutation = useCrearSalarioPlus()
  const actualizarPlusMutation = useActualizarSalarioPlus()
  const eliminarPlusMutation = useEliminarSalarioPlus()

  const handleBaseSubmit = async (data: SalarioBaseFormData) => {
    try {
      if (editingBase) {
        await actualizarBaseMutation.mutateAsync({ id: editingBase.id, data })
        toast.success('Salario base actualizado')
      } else {
        await crearBaseMutation.mutateAsync(data)
        toast.success('Salario base creado')
      }
      setBaseDialogOpen(false)
      setEditingBase(null)
    } catch {
      toast.error('Error al guardar salario base')
    }
  }

  const handleDeleteBase = async () => {
    if (!deleteBase) return
    try {
      await eliminarBaseMutation.mutateAsync(deleteBase.id)
      toast.success('Salario base eliminado')
      setDeleteBase(null)
    } catch {
      toast.error('Error al eliminar salario base')
    }
  }

  const handlePlusSubmit = async (data: SalarioPlusFormData) => {
    try {
      if (editingPlus) {
        await actualizarPlusMutation.mutateAsync({ id: editingPlus.id, data })
        toast.success('Salario plus actualizado')
      } else {
        await crearPlusMutation.mutateAsync(data)
        toast.success('Salario plus creado')
      }
      setPlusDialogOpen(false)
      setEditingPlus(null)
    } catch {
      toast.error('Error al guardar salario plus')
    }
  }

  const handleDeletePlus = async () => {
    if (!deletePlus) return
    try {
      await eliminarPlusMutation.mutateAsync(deletePlus.id)
      toast.success('Salario plus eliminado')
      setDeletePlus(null)
    } catch {
      toast.error('Error al eliminar salario plus')
    }
  }

  const openCreateBase = () => {
    setEditingBase(null)
    setBaseDialogOpen(true)
  }

  const openEditBase = (item: SalarioBase) => {
    setEditingBase(item)
    setBaseDialogOpen(true)
  }

  const openCreatePlus = () => {
    setEditingPlus(null)
    setPlusDialogOpen(true)
  }

  const openEditPlus = (item: SalarioPlus) => {
    setEditingPlus(item)
    setPlusDialogOpen(true)
  }

  const renderError = (message: string, onRetry: () => void) => (
    <div className="flex flex-col items-center gap-4 rounded-lg border border-destructive/50 bg-destructive/5 p-8 text-center">
      <p className="text-sm text-destructive">{message}</p>
      <Button variant="outline" size="sm" onClick={onRetry}>Reintentar</Button>
    </div>
  )

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Grilla Salarial</h1>
          <p className="text-sm text-muted-foreground">
            Configuración de salarios base y plus del tenant
          </p>
        </div>
      </div>

      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList>
          <TabsTrigger value="base">Salarios Base</TabsTrigger>
          <TabsTrigger value="plus">Salarios Plus</TabsTrigger>
        </TabsList>

        <TabsContent value="base" className="space-y-4">
          <div className="flex justify-end">
            <Button onClick={openCreateBase}>
              <Plus className="mr-2 h-4 w-4" />
              Crear salario base
            </Button>
          </div>

          {loadingBases ? (
            <Spinner variant="full-page" size="lg" />
          ) : errorBases ? (
            renderError('Error al cargar salarios base', refetchBases)
          ) : bases && bases.length > 0 ? (
            <div className="rounded-md border">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Rol</TableHead>
                    <TableHead className="text-right">Monto</TableHead>
                    <TableHead>Vigencia desde</TableHead>
                    <TableHead>Vigencia hasta</TableHead>
                    <TableHead>Estado</TableHead>
                    <TableHead className="text-right">Acciones</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {bases.map((item) => (
                    <TableRow key={item.id}>
                      <TableCell className="font-medium">{item.rol}</TableCell>
                      <TableCell className="text-right">${item.monto.toLocaleString('es-AR')}</TableCell>
                      <TableCell>{item.vigencia_desde}</TableCell>
                      <TableCell>{item.vigencia_hasta || '—'}</TableCell>
                      <TableCell>
                        <StatusBadge variant={item.activo ? 'active' : 'inactive'}>
                          {item.activo ? 'Activo' : 'Inactivo'}
                        </StatusBadge>
                      </TableCell>
                      <TableCell className="text-right">
                        <Button variant="ghost" size="icon" onClick={() => openEditBase(item)}>
                          <Pencil className="h-4 w-4" />
                        </Button>
                        <Button variant="ghost" size="icon" onClick={() => setDeleteBase(item)}>
                          <Trash2 className="h-4 w-4 text-destructive" />
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          ) : (
            <div className="flex flex-col items-center gap-2 py-12 text-center">
              <p className="text-sm text-muted-foreground">No hay salarios base configurados</p>
            </div>
          )}
        </TabsContent>

        <TabsContent value="plus" className="space-y-4">
          <div className="flex justify-end">
            <Button onClick={openCreatePlus}>
              <Plus className="mr-2 h-4 w-4" />
              Crear salario plus
            </Button>
          </div>

          {loadingPlus ? (
            <Spinner variant="full-page" size="lg" />
          ) : errorPlus ? (
            renderError('Error al cargar salarios plus', refetchPlus)
          ) : plus && plus.length > 0 ? (
            <div className="rounded-md border">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Grupo</TableHead>
                    <TableHead>Rol</TableHead>
                    <TableHead className="text-right">Monto</TableHead>
                    <TableHead>Vigencia desde</TableHead>
                    <TableHead>Vigencia hasta</TableHead>
                    <TableHead className="text-right">Acciones</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {plus.map((item) => (
                    <TableRow key={item.id}>
                      <TableCell className="font-medium">{item.grupo}</TableCell>
                      <TableCell>{item.rol}</TableCell>
                      <TableCell className="text-right">${item.monto.toLocaleString('es-AR')}</TableCell>
                      <TableCell>{item.vigencia_desde}</TableCell>
                      <TableCell>{item.vigencia_hasta || '—'}</TableCell>
                      <TableCell className="text-right">
                        <Button variant="ghost" size="icon" onClick={() => openEditPlus(item)}>
                          <Pencil className="h-4 w-4" />
                        </Button>
                        <Button variant="ghost" size="icon" onClick={() => setDeletePlus(item)}>
                          <Trash2 className="h-4 w-4 text-destructive" />
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          ) : (
            <div className="flex flex-col items-center gap-2 py-12 text-center">
              <p className="text-sm text-muted-foreground">No hay salarios plus configurados</p>
            </div>
          )}
        </TabsContent>
      </Tabs>

      {/* Base Dialog */}
      <Dialog open={baseDialogOpen} onOpenChange={setBaseDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{editingBase ? 'Editar salario base' : 'Crear salario base'}</DialogTitle>
            <DialogDescription>
              {editingBase ? 'Modificá los datos del salario base' : 'Completá los datos para crear un nuevo salario base'}
            </DialogDescription>
          </DialogHeader>
          <SalarioBaseForm
            salario={editingBase ?? undefined}
            onSubmit={handleBaseSubmit}
            isSubmitting={crearBaseMutation.isPending || actualizarBaseMutation.isPending}
          />
        </DialogContent>
      </Dialog>

      {/* Plus Dialog */}
      <Dialog open={plusDialogOpen} onOpenChange={setPlusDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{editingPlus ? 'Editar salario plus' : 'Crear salario plus'}</DialogTitle>
            <DialogDescription>
              {editingPlus ? 'Modificá los datos del salario plus' : 'Completá los datos para crear un nuevo salario plus'}
            </DialogDescription>
          </DialogHeader>
          <SalarioPlusForm
            salario={editingPlus ?? undefined}
            onSubmit={handlePlusSubmit}
            isSubmitting={crearPlusMutation.isPending || actualizarPlusMutation.isPending}
          />
        </DialogContent>
      </Dialog>

      {/* Delete Confirmations */}
      <ConfirmDialog
        open={!!deleteBase}
        onOpenChange={() => setDeleteBase(null)}
        title="Eliminar salario base"
        description="¿Estás seguro de eliminar este salario base?"
        confirmLabel="Eliminar"
        variant="destructive"
        onConfirm={handleDeleteBase}
        isLoading={eliminarBaseMutation.isPending}
      />
      <ConfirmDialog
        open={!!deletePlus}
        onOpenChange={() => setDeletePlus(null)}
        title="Eliminar salario plus"
        description="¿Estás seguro de eliminar este salario plus?"
        confirmLabel="Eliminar"
        variant="destructive"
        onConfirm={handleDeletePlus}
        isLoading={eliminarPlusMutation.isPending}
      />
    </div>
  )
}
