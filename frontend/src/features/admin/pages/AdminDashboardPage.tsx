import { useNavigate } from 'react-router-dom'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/components/ui/card'
import { usePermissions } from '@/shared/hooks/usePermissions'
import { BookOpen, Users, GraduationCap, FolderTree, Shield, FileText } from 'lucide-react'

const adminCards = [
  {
    title: 'Carreras',
    description: 'Gestión de carreras del tenant',
    icon: BookOpen,
    path: '/admin/carreras',
    permission: 'estructura:gestionar',
  },
  {
    title: 'Cohortes',
    description: 'Gestión de cohortes por carrera',
    icon: FolderTree,
    path: '/admin/cohortes',
    permission: 'estructura:gestionar',
  },
  {
    title: 'Materias',
    description: 'Catálogo de materias',
    icon: GraduationCap,
    path: '/admin/materias',
    permission: 'estructura:gestionar',
  },
  {
    title: 'Usuarios',
    description: 'Usuarios del tenant',
    icon: Users,
    path: '/admin/usuarios',
    permission: 'usuarios:gestionar',
  },
  {
    title: 'Panel de Auditoría',
    description: 'Métricas y dashboard de actividad',
    icon: Shield,
    path: '/admin/auditoria',
    permission: 'auditoria:ver',
  },
  {
    title: 'Log de Auditoría',
    description: 'Registro completo de acciones',
    icon: FileText,
    path: '/admin/auditoria/log',
    permission: 'auditoria:ver',
  },
]

export default function AdminDashboardPage() {
  const navigate = useNavigate()
  const { hasPermission } = usePermissions()

  const visibleCards = adminCards.filter(
    (card) => !card.permission || hasPermission(card.permission),
  )

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-heading text-2xl font-semibold tracking-tight">
          Administración
        </h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Gestión del tenant: estructura académica, usuarios y auditoría
        </p>
      </div>

      <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
        {visibleCards.map((card) => {
          const Icon = card.icon
          return (
            <Card
              key={card.path}
              className="hover-lift cursor-pointer"
              onClick={() => navigate(card.path)}
            >
              <CardHeader>
                <div className="flex items-center gap-3">
                  <div className="rounded-lg border bg-background p-2">
                    <Icon className="h-5 w-5 text-primary" />
                  </div>
                  <div>
                    <CardTitle className="font-heading text-base">
                      {card.title}
                    </CardTitle>
                    <CardDescription>{card.description}</CardDescription>
                  </div>
                </div>
              </CardHeader>
            </Card>
          )
        })}
      </div>
    </div>
  )
}
