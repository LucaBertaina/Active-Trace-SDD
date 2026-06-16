import { Card, CardContent, CardHeader, CardTitle } from '@/shared/components/ui/card'
import { Skeleton } from '@/shared/components/ui/skeleton'
import { Users, CalendarCheck, BookOpen, ClipboardList } from 'lucide-react'
import type { MetricasColoquios } from '@/features/coordinacion/coloquios/types'

interface MetricasCardsProps {
  data?: MetricasColoquios
  isLoading?: boolean
  error?: string | null
}

const cards = [
  {
    key: 'total_alumnos',
    label: 'Total Alumnos',
    icon: Users,
    color: 'text-blue-600',
    bgColor: 'bg-blue-100 dark:bg-blue-900/30',
  },
  {
    key: 'instancias_activas',
    label: 'Instancias Activas',
    icon: CalendarCheck,
    color: 'text-green-600',
    bgColor: 'bg-green-100 dark:bg-green-900/30',
  },
  {
    key: 'reservas_activas',
    label: 'Reservas Activas',
    icon: BookOpen,
    color: 'text-purple-600',
    bgColor: 'bg-purple-100 dark:bg-purple-900/30',
  },
  {
    key: 'notas_registradas',
    label: 'Notas Registradas',
    icon: ClipboardList,
    color: 'text-orange-600',
    bgColor: 'bg-orange-100 dark:bg-orange-900/30',
  },
] as const

export function MetricasCards({ data, isLoading, error }: MetricasCardsProps) {
  if (error) {
    return (
      <div className="grid gap-4 md:grid-cols-4">
        {cards.map((card) => (
          <Card key={card.key}>
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                {card.label}
              </CardTitle>
              <div className={`rounded-lg p-2 ${card.bgColor}`}>
                <card.icon className={`h-4 w-4 ${card.color}`} />
              </div>
            </CardHeader>
            <CardContent>
              <p className="text-2xl font-bold">—</p>
            </CardContent>
          </Card>
        ))}
      </div>
    )
  }

  return (
    <div className="grid gap-4 md:grid-cols-4">
      {cards.map((card) => {
        const value = data?.[card.key as keyof MetricasColoquios]
        return (
          <Card key={card.key}>
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                {card.label}
              </CardTitle>
              <div className={`rounded-lg p-2 ${card.bgColor}`}>
                <card.icon className={`h-4 w-4 ${card.color}`} />
              </div>
            </CardHeader>
            <CardContent>
              {isLoading ? (
                <Skeleton className="h-8 w-16" />
              ) : (
                <p className="text-2xl font-bold">
                  {typeof value === 'number' ? value : '—'}
                </p>
              )}
            </CardContent>
          </Card>
        )
      })}
    </div>
  )
}
