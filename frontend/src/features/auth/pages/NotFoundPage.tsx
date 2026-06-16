import { Link } from 'react-router-dom'
import { Home } from 'lucide-react'
import { Button } from '@/shared/components/ui/button'

export default function NotFoundPage() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-slate-50 to-slate-100 p-4">
      <div className="text-center">
        <h1 className="text-6xl font-bold text-primary">404</h1>
        <h2 className="mt-4 text-2xl font-semibold text-foreground">
          Página no encontrada
        </h2>
        <p className="mt-2 text-muted-foreground">
          La página que estás buscando no existe o ha sido movida.
        </p>
        <div className="mt-6">
          <Link to="/dashboard">
            <Button>
              <Home className="mr-2 h-4 w-4" />
              Volver al inicio
            </Button>
          </Link>
        </div>
      </div>
    </div>
  )
}
