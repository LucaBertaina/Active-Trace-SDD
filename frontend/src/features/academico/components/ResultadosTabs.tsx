import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/shared/components/ui/tabs'
import { TablaAtrasados } from './TablaAtrasados'
import { TablaRanking } from './TablaRanking'
import { NotasFinales } from './NotasFinales'
import { ReportesRapidos } from './ReportesRapidos'

interface ResultadosTabsProps {
  materiaId: string
}

export function ResultadosTabs({ materiaId }: ResultadosTabsProps) {
  return (
    <Tabs defaultValue="atrasados" className="w-full">
      <TabsList className="w-full justify-start">
        <TabsTrigger value="atrasados">Atrasados</TabsTrigger>
        <TabsTrigger value="ranking">Ranking</TabsTrigger>
        <TabsTrigger value="notas-finales">Notas Finales</TabsTrigger>
        <TabsTrigger value="reportes">Reportes</TabsTrigger>
      </TabsList>
      <TabsContent value="atrasados">
        <TablaAtrasados materiaId={materiaId} />
      </TabsContent>
      <TabsContent value="ranking">
        <TablaRanking materiaId={materiaId} />
      </TabsContent>
      <TabsContent value="notas-finales">
        <NotasFinales materiaId={materiaId} />
      </TabsContent>
      <TabsContent value="reportes">
        <ReportesRapidos materiaId={materiaId} />
      </TabsContent>
    </Tabs>
  )
}
