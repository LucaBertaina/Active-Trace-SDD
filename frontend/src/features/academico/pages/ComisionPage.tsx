import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { Button } from '@/shared/components/ui/button'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/shared/components/ui/tabs'

import { ImportacionForm } from '@/features/academico/components/ImportacionForm'
import { UmbralConfig } from '@/features/academico/components/UmbralConfig'
import { ResultadosTabs } from '@/features/academico/components/ResultadosTabs'
import { EntregasSinCorregir } from '@/features/academico/components/EntregasSinCorregir'
import { ComunicacionAtrasados } from '@/features/academico/components/ComunicacionAtrasados'
import { MonitoreoEstudiantes } from '@/features/academico/components/MonitoreoEstudiantes'

export default function ComisionPage() {
  const { materiaId } = useParams<{ materiaId: string }>()
  const navigate = useNavigate()

  if (!materiaId) {
    return (
      <div className="flex flex-col items-center gap-4 py-20 text-center">
        <h2 className="text-xl font-semibold">Comisión no encontrada</h2>
        <p className="text-sm text-muted-foreground">
          No se especificó una comisión válida
        </p>
        <Button onClick={() => navigate('/academico')}>
          <ArrowLeft className="mr-2 h-4 w-4" />
          Volver a comisiones
        </Button>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Button
          variant="ghost"
          size="icon"
          onClick={() => navigate('/academico')}
          aria-label="Volver a comisiones"
        >
          <ArrowLeft className="h-5 w-5" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold tracking-tight">
            Comisión
          </h1>
          <p className="text-sm text-muted-foreground">
            Gestioná calificaciones, resultados y comunicación
          </p>
        </div>
      </div>

      {/* Tabs */}
      <Tabs defaultValue="importar" className="w-full">
        <TabsList className="w-full justify-start overflow-x-auto">
          <TabsTrigger value="importar">Importar</TabsTrigger>
          <TabsTrigger value="umbral">Umbral</TabsTrigger>
          <TabsTrigger value="resultados">Resultados</TabsTrigger>
          <TabsTrigger value="entregas">Entregas</TabsTrigger>
          <TabsTrigger value="comunicacion">Comunicación</TabsTrigger>
          <TabsTrigger value="monitoreo">Monitoreo</TabsTrigger>
        </TabsList>

        <TabsContent value="importar" className="mt-4">
          <ImportacionForm materiaId={materiaId} />
        </TabsContent>

        <TabsContent value="umbral" className="mt-4">
          <UmbralConfig materiaId={materiaId} />
        </TabsContent>

        <TabsContent value="resultados" className="mt-4">
          <ResultadosTabs materiaId={materiaId} />
        </TabsContent>

        <TabsContent value="entregas" className="mt-4">
          <EntregasSinCorregir materiaId={materiaId} />
        </TabsContent>

        <TabsContent value="comunicacion" className="mt-4">
          <ComunicacionAtrasados materiaId={materiaId} />
        </TabsContent>

        <TabsContent value="monitoreo" className="mt-4">
          <MonitoreoEstudiantes materiaId={materiaId} />
        </TabsContent>
      </Tabs>
    </div>
  )
}
