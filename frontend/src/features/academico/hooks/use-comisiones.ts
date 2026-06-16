import { useQuery } from '@tanstack/react-query'
import { fetchMisComisiones } from '@/features/academico/services/academico-service'
import type { Comision } from '@/features/academico/types'

const MOCK_COMISIONES: Comision[] = [
  {
    materia_id: 'mock-1',
    materia_nombre: 'Matemática I',
    cohorte: '2025',
    cantidad_alumnos: 32,
    actividades_aprobadas: 5,
    total_actividades: 10,
    rol: 'PROFESOR',
    estado: 'activo',
  },
  {
    materia_id: 'mock-2',
    materia_nombre: 'Física I',
    cohorte: '2025',
    cantidad_alumnos: 28,
    actividades_aprobadas: 7,
    total_actividades: 10,
    rol: 'PROFESOR',
    estado: 'activo',
  },
]

export function useComisiones() {
  return useQuery<Comision[]>({
    queryKey: ['comisiones'],
    queryFn: fetchMisComisiones,
    placeholderData: MOCK_COMISIONES,
  })
}
