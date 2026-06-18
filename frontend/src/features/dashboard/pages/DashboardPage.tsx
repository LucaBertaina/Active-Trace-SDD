import { useAuth } from '@/shared/contexts/AuthContext'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/components/ui/card'
import { CalendarDays, Bell, MessageSquare, TrendingUp, Users, GraduationCap } from 'lucide-react'

const kpiCards = [
  {
    title: 'Próximos encuentros',
    description: 'No hay encuentros programados',
    icon: CalendarDays,
    variant: 'default' as const,
  },
  {
    title: 'Comunicaciones pendientes',
    description: 'No hay comunicaciones pendientes',
    icon: MessageSquare,
    variant: 'warning' as const,
  },
  {
    title: 'Alertas activas',
    description: 'No hay alertas activas',
    icon: Bell,
    variant: 'destructive' as const,
  },
]

export default function DashboardPage() {
  const { user } = useAuth()

  return (
    <div className="space-y-8">
      {/* Welcome header */}
      <div>
        <h1 className="font-heading text-3xl font-semibold tracking-tight">
          Dashboard
        </h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Bienvenido, {user?.nombre} {user?.apellido}
        </p>
      </div>

      {/* KPI Cards */}
      <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
        {kpiCards.map((kpi) => {
          const Icon = kpi.icon
          return (
            <Card
              key={kpi.title}
              className="hover-lift cursor-pointer"
            >
              <CardHeader className="flex flex-row items-center justify-between pb-2">
                <CardTitle className="font-heading text-sm font-medium">
                  {kpi.title}
                </CardTitle>
                <div className="rounded-lg border bg-background p-2">
                  <Icon className="h-4 w-4 text-primary" />
                </div>
              </CardHeader>
              <CardContent>
                <CardDescription className="text-xs">
                  {kpi.description}
                </CardDescription>
              </CardContent>
            </Card>
          )
        })}
      </div>

      {/* Quick stats */}
      <div className="grid gap-5 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="font-heading text-base">Resumen rápido</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center gap-3">
              <div className="rounded-lg bg-primary/10 p-2">
                <Users className="h-4 w-4 text-primary" />
              </div>
              <div>
                <p className="text-sm font-medium">Docentes activos</p>
                <p className="text-xs text-muted-foreground">Este cuatrimestre</p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <div className="rounded-lg bg-secondary/10 p-2">
                <GraduationCap className="h-4 w-4 text-secondary" />
              </div>
              <div>
                <p className="text-sm font-medium">Comisiones activas</p>
                <p className="text-xs text-muted-foreground">Período actual</p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <div className="rounded-lg bg-accent p-2">
                <TrendingUp className="h-4 w-4 text-accent-foreground" />
              </div>
              <div>
                <p className="text-sm font-medium">Liquidaciones del mes</p>
                <p className="text-xs text-muted-foreground">Pendientes de revisión</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="font-heading text-base">Actividad reciente</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="py-8 text-center text-sm text-muted-foreground">
              Sin actividad reciente para mostrar
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
