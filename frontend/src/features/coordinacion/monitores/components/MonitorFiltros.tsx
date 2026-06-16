import { FilterBar, type FilterOption } from '@/shared/components/ui/FilterBar'

const FILTER_OPTIONS: FilterOption[] = [
  { key: 'busqueda', label: 'Búsqueda', type: 'text', placeholder: 'Nombre o legajo...' },
  { key: 'materia', label: 'Materia', type: 'text' },
  { key: 'regional', label: 'Regional', type: 'text' },
  { key: 'comision', label: 'Comisión', type: 'text' },
  {
    key: 'estado',
    label: 'Estado',
    type: 'select',
    options: [
      { value: 'Al día', label: 'Al día' },
      { value: 'Atrasado', label: 'Atrasado' },
      { value: 'Sin entregas', label: 'Sin entregas' },
    ],
  },
  { key: 'fecha_desde', label: 'Fecha desde', type: 'date' },
  { key: 'fecha_hasta', label: 'Fecha hasta', type: 'date' },
]

interface MonitorFiltrosProps {
  filters: Record<string, string>
  onFilterChange: (key: string, value: string) => void
  onClear: () => void
}

export function MonitorFiltros({ filters, onFilterChange, onClear }: MonitorFiltrosProps) {
  return (
    <FilterBar
      filters={filters}
      options={FILTER_OPTIONS}
      onFilterChange={onFilterChange}
      onClear={onClear}
    />
  )
}
