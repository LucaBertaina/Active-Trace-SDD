import { EncuentrosTable } from '@/features/coordinacion/encuentros/components/EncuentrosTable'
import { useEncuentrosAdmin } from '@/features/coordinacion/encuentros/hooks/useEncuentros'

export default function EncuentrosAdminPage() {
  const { data: encuentros, isLoading, error, refetch } = useEncuentrosAdmin()

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Encuentros</h1>
        <p className="text-sm text-muted-foreground">
          Vista transversal de todos los encuentros del tenant
        </p>
      </div>

      <EncuentrosTable
        data={encuentros ?? []}
        isLoading={isLoading}
        error={error ? 'Error al cargar encuentros' : null}
        onRetry={refetch}
      />
    </div>
  )
}
