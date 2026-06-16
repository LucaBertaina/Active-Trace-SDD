import { useState } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/components/ui/card'
import { Button } from '@/shared/components/ui/button'
import { Badge } from '@/shared/components/ui/badge'
import { Link } from 'react-router-dom'
import {
  Users,
  Bell,
  CheckSquare,
  Monitor,
  Calendar,
  ClipboardCheck,
  Settings,
  ArrowRight,
  AlertCircle,
  Clock,
} from 'lucide-react'

interface ModuleCard {
  title: string
  description: string
  icon: React.ReactNode
  path: string
  badge?: string
  actionLabel: string
  stats?: { label: string; value: string }[]
}

const MODULES: ModuleCard[] = [
  {
    title: 'Equipos Docentes',
    description: 'Gestioná asignaciones, cloná equipos y administrá vigencias.',
    icon: <Users className="h-5 w-5" />,
    path: '/coordinacion/equipos',
    actionLabel: 'Gestionar equipos',
    stats: [
      { label: 'Asignados', value: '12' },
      { label: 'Pendientes', value: '3' },
    ],
  },
  {
    title: 'Avisos',
    description: 'Publicá y administrá comunicaciones dirigidas a la comunidad.',
    icon: <Bell className="h-5 w-5" />,
    path: '/coordinacion/avisos',
    badge: '2 activos',
    actionLabel: 'Ver avisos',
    stats: [
      { label: 'Publicados', value: '8' },
      { label: 'Borradores', value: '2' },
    ],
  },
  {
    title: 'Tareas',
    description: 'Gestioná tareas del equipo docente y de coordinación.',
    icon: <CheckSquare className="h-5 w-5" />,
    path: '/coordinacion/tareas',
    actionLabel: 'Ver tareas',
    stats: [
      { label: 'Pendientes', value: '5' },
      { label: 'Vencidas', value: '1' },
    ],
  },
  {
    title: 'Monitores',
    description: 'Visualizá el estado general de cursadas y alumnos.',
    icon: <Monitor className="h-5 w-5" />,
    path: '/coordinacion/monitores',
    actionLabel: 'Ir al monitor',
    stats: [
      { label: 'Cursadas', value: '6' },
      { label: 'Alumnos', value: '180' },
    ],
  },
  {
    title: 'Encuentros',
    description: 'Administrá fechas, horarios y registro de encuentros.',
    icon: <Calendar className="h-5 w-5" />,
    path: '/coordinacion/encuentros',
    actionLabel: 'Gestionar encuentros',
    badge: 'Hoy: 2',
    stats: [
      { label: 'Próximos', value: '4' },
      { label: 'Completados', value: '24' },
    ],
  },
  {
    title: 'Coloquios',
    description: 'Administrá fechas, mesas y alumnado citado a coloquio.',
    icon: <ClipboardCheck className="h-5 w-5" />,
    path: '/coordinacion/coloquios',
    actionLabel: 'Gestionar coloquios',
    stats: [
      { label: 'Próximos', value: '2' },
      { label: 'Pendientes', value: '8' },
    ],
  },
  {
    title: 'Setup Cuatrimestre',
    description: 'Configurá un nuevo período académico paso a paso.',
    icon: <Settings className="h-5 w-5" />,
    path: '/coordinacion/setup',
    actionLabel: 'Iniciar setup',
  },
]

function StatCard({ icon, title, stats, path, badge, actionLabel, description }: ModuleCard & { index: number }) {
  return (
    <Card className="transition-shadow hover:shadow-md">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="rounded-md border bg-muted/50 p-2">
              {icon}
            </div>
            <CardTitle className="text-base">{title}</CardTitle>
          </div>
          {badge && (
            <Badge variant="secondary" className="text-xs">
              {badge}
            </Badge>
          )}
        </div>
        <CardDescription className="text-xs">{description}</CardDescription>
      </CardHeader>
      <CardContent>
        {stats && stats.length > 0 && (
          <div className="mb-3 grid grid-cols-2 gap-2">
            {stats.map((s) => (
              <div key={s.label} className="rounded-md bg-muted/50 px-2 py-1.5 text-center">
                <p className="text-lg font-semibold leading-none">{s.value}</p>
                <p className="text-[10px] text-muted-foreground">{s.label}</p>
              </div>
            ))}
          </div>
        )}
        <Button variant="outline" size="sm" className="w-full" asChild>
          <Link to={path}>
            {actionLabel}
            <ArrowRight className="ml-2 h-3 w-3" />
          </Link>
        </Button>
      </CardContent>
    </Card>
  )
}

export default function CoordinacionDashboardPage() {
  const [alerts] = useState([
    { message: '3 docentes sin asignación en la nueva cohorte', type: 'warning' as const },
    { message: '2 tareas están vencidas', type: 'error' as const },
  ])

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Coordinación</h1>
        <p className="text-sm text-muted-foreground">
          Panel central de gestión académica y administrativa
        </p>
      </div>

      {alerts.length > 0 && (
        <div className="space-y-2">
          {alerts.map((a, i) => (
            <div
              key={i}
              className={`flex items-center gap-2 rounded-lg border px-4 py-3 text-sm ${
                a.type === 'error'
                  ? 'border-red-200 bg-red-50 text-red-800 dark:border-red-800 dark:bg-red-950 dark:text-red-200'
                  : 'border-amber-200 bg-amber-50 text-amber-800 dark:border-amber-800 dark:bg-amber-950 dark:text-amber-200'
              }`}
            >
              {a.type === 'error' ? (
                <AlertCircle className="h-4 w-4 shrink-0" />
              ) : (
                <Clock className="h-4 w-4 shrink-0" />
              )}
              <span>{a.message}</span>
            </div>
          ))}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {MODULES.map((mod, i) => (
          <StatCard key={mod.path} {...mod} index={i} />
        ))}
      </div>
    </div>
  )
}
