import { Tabs, TabsList, TabsTrigger } from '@/shared/components/ui/tabs'

export type Segmento = 'general' | 'nexo' | 'factura'

interface LiquidacionSegmentFilterProps {
  value: Segmento
  onChange: (value: Segmento) => void
  counts?: {
    general: number
    nexo: number
    factura: number
  }
}

export function LiquidacionSegmentFilter({ value, onChange, counts }: LiquidacionSegmentFilterProps) {
  return (
    <Tabs value={value} onValueChange={(v) => onChange(v as Segmento)}>
      <TabsList>
        <TabsTrigger value="general">
          General
          {counts && <span className="ml-1.5 text-xs text-muted-foreground">({counts.general})</span>}
        </TabsTrigger>
        <TabsTrigger value="nexo">
          NEXO
          {counts && <span className="ml-1.5 text-xs text-muted-foreground">({counts.nexo})</span>}
        </TabsTrigger>
        <TabsTrigger value="factura">
          Excluidos por factura
          {counts && <span className="ml-1.5 text-xs text-muted-foreground">({counts.factura})</span>}
        </TabsTrigger>
      </TabsList>
    </Tabs>
  )
}
