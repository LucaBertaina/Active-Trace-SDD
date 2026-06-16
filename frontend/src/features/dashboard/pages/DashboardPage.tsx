import { useAuth } from '@/shared/contexts/AuthContext'

export default function DashboardPage() {
  const { user } = useAuth()

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Dashboard</h1>
        <p className="text-muted-foreground">
          Bienvenido, {user?.nombre} {user?.apellido}
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        <div className="rounded-lg border p-4">
          <h3 className="font-semibold">Próximos encuentros</h3>
          <p className="text-sm text-muted-foreground">No hay encuentros programados</p>
        </div>
        <div className="rounded-lg border p-4">
          <h3 className="font-semibold">Comunicaciones pendientes</h3>
          <p className="text-sm text-muted-foreground">No hay comunicaciones pendientes</p>
        </div>
        <div className="rounded-lg border p-4">
          <h3 className="font-semibold">Alertas</h3>
          <p className="text-sm text-muted-foreground">No hay alertas activas</p>
        </div>
      </div>
    </div>
  )
}
