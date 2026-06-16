import { Input } from '@/shared/components/ui/input'
import { Button } from '@/shared/components/ui/button'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/shared/components/ui/select'
import { X, Search } from 'lucide-react'
import { cn } from '@/lib/utils'

export interface FilterOption {
  key: string
  label: string
  type: 'text' | 'select' | 'date'
  placeholder?: string
  options?: { value: string; label: string }[]
}

interface FilterBarProps {
  filters: Record<string, string>
  options: FilterOption[]
  onFilterChange: (key: string, value: string) => void
  onClear: () => void
  className?: string
}

export function FilterBar({
  filters,
  options,
  onFilterChange,
  onClear,
  className,
}: FilterBarProps) {
  const hasActiveFilters = Object.values(filters).some((v) => v !== '')

  return (
    <div className={cn('flex flex-wrap items-end gap-3', className)}>
      {options.map((option) => {
        if (option.type === 'select' && option.options) {
          return (
            <div key={option.key} className="min-w-[160px]">
              <label className="mb-1 block text-xs font-medium text-muted-foreground">
                {option.label}
              </label>
              <Select
                value={filters[option.key] ?? ''}
                onValueChange={(value) => onFilterChange(option.key, value)}
              >
                <SelectTrigger>
                  <SelectValue placeholder={option.placeholder ?? option.label} />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">Todos</SelectItem>
                  {option.options.map((opt) => (
                    <SelectItem key={opt.value} value={opt.value}>
                      {opt.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          )
        }

        if (option.type === 'text') {
          return (
            <div key={option.key} className="min-w-[200px]">
              <label className="mb-1 block text-xs font-medium text-muted-foreground">
                {option.label}
              </label>
              <div className="relative">
                <Search className="absolute left-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                <Input
                  placeholder={option.placeholder ?? `Buscar por ${option.label.toLowerCase()}...`}
                  value={filters[option.key] ?? ''}
                  onChange={(e) => onFilterChange(option.key, e.target.value)}
                  className="pl-8"
                />
              </div>
            </div>
          )
        }

        if (option.type === 'date') {
          return (
            <div key={option.key} className="min-w-[160px]">
              <label className="mb-1 block text-xs font-medium text-muted-foreground">
                {option.label}
              </label>
              <Input
                type="date"
                value={filters[option.key] ?? ''}
                onChange={(e) => onFilterChange(option.key, e.target.value)}
              />
            </div>
          )
        }

        return null
      })}

      {hasActiveFilters && (
        <Button
          variant="ghost"
          size="sm"
          onClick={onClear}
          className="mb-0.5"
        >
          <X className="mr-1 h-4 w-4" />
          Limpiar filtros
        </Button>
      )}
    </div>
  )
}
