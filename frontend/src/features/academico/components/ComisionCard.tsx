import { Card, CardContent, CardHeader, CardTitle } from '@/shared/components/ui/card'
import { Badge } from '@/shared/components/ui/badge'
import { Progress } from '@/shared/components/ui/progress'
import { Users, GraduationCap } from 'lucide-react'
import type { Comision } from '@/features/academico/types'

interface ComisionCardProps {
  comision: Comision
  onClick: (materiaId: string) => void
}

export function ComisionCard({ comision, onClick }: ComisionCardProps) {
  const progreso =
    comision.total_actividades > 0
      ? Math.round(
          (comision.actividades_aprobadas / comision.total_actividades) * 100,
        )
      : 0

  return (
    <Card
      className="cursor-pointer transition-all hover:shadow-md hover:border-primary/50"
      onClick={() => onClick(comision.materia_id)}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') onClick(comision.materia_id)
      }}
      aria-label={`Ver comisión de ${comision.materia_nombre}`}
    >
      <CardHeader className="pb-2">
        <div className="flex items-start justify-between">
          <CardTitle className="text-lg">{comision.materia_nombre}</CardTitle>
          <Badge variant="secondary">{comision.cohorte}</Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="flex items-center gap-4 text-sm text-muted-foreground">
          <span className="flex items-center gap-1">
            <Users className="h-4 w-4" />
            {comision.cantidad_alumnos} alumnos
          </span>
          <span className="flex items-center gap-1">
            <GraduationCap className="h-4 w-4" />
            {comision.rol}
          </span>
        </div>
        <div className="space-y-1">
          <div className="flex justify-between text-sm">
            <span className="text-muted-foreground">Progreso</span>
            <span className="font-medium">{progreso}%</span>
          </div>
          <Progress value={progreso} className="h-2" />
        </div>
      </CardContent>
    </Card>
  )
}
