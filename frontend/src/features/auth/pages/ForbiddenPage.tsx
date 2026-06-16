import { Link } from 'react-router-dom'
import { ShieldX } from 'lucide-react'
import { Button } from '@/shared/components/ui/button'

export default function ForbiddenPage() {
  return (
    <div className="flex min-h-screen items-center justify-center p-4">
      <div className="text-center">
        <ShieldX className="mx-auto h-16 w-16 text-destructive" />
        <h1 className="mt-4 text-2xl font-semibold text-foreground">
          Sin permisos suficientes
        </h1>
        <p className="mt-2 text-muted-foreground">
          No tenés los permisos necesarios para acceder a esta página.
        </p>
        <div className="mt-6">
          <Link to="/dashboard">
            <Button variant="outline">
              Volver al inicio
            </Button>
          </Link>
        </div>
      </div>
    </div>
  )
}
