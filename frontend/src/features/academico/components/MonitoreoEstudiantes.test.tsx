import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithProviders } from '@/test/utils'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { MonitoreoEstudiantes } from './MonitoreoEstudiantes'

vi.mock('@/features/academico/services/academico-service', () => ({
  fetchMonitoreo: vi.fn(),
}))

import { fetchMonitoreo } from '@/features/academico/services/academico-service'

const mockEstudiantes = [
  {
    legajo: '12345',
    nombre: 'Juan',
    apellido: 'Pérez',
    actividades_entregadas: 8,
    actividades_corregidas: 8,
    ultima_entrega: '2025-03-15',
    estado: 'Al día' as const,
  },
  {
    legajo: '12346',
    nombre: 'María',
    apellido: 'García',
    actividades_entregadas: 5,
    actividades_corregidas: 3,
    ultima_entrega: '2025-03-10',
    estado: 'Atrasado' as const,
  },
  {
    legajo: '12347',
    nombre: 'Carlos',
    apellido: 'López',
    actividades_entregadas: 0,
    actividades_corregidas: 0,
    ultima_entrega: null,
    estado: 'Sin entregas' as const,
  },
]

function renderComponent(materiaId = 'mock-1') {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
    },
  })
  return renderWithProviders(
    <QueryClientProvider client={queryClient}>
      <MonitoreoEstudiantes materiaId={materiaId} />
    </QueryClientProvider>,
  )
}

describe('MonitoreoEstudiantes', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('shows loading state', () => {
    vi.mocked(fetchMonitoreo).mockReturnValue(new Promise(() => {}))
    renderComponent()
    expect(screen.getByRole('status')).toBeInTheDocument()
  })

  it('shows all estudiantes when data loads', async () => {
    vi.mocked(fetchMonitoreo).mockResolvedValue(mockEstudiantes)
    renderComponent()
    await waitFor(() => {
      expect(screen.getByText('Pérez, Juan')).toBeInTheDocument()
      expect(screen.getByText('García, María')).toBeInTheDocument()
      expect(screen.getByText('López, Carlos')).toBeInTheDocument()
    })
  })

  it('filters by nombre', async () => {
    vi.mocked(fetchMonitoreo).mockResolvedValue(mockEstudiantes)
    renderComponent()
    await waitFor(() => {
      expect(screen.getByText('Pérez, Juan')).toBeInTheDocument()
    })

    const searchInput = screen.getByPlaceholderText('Buscar por nombre o legajo...')
    await userEvent.type(searchInput, 'García')

    expect(screen.getByText('García, María')).toBeInTheDocument()
    expect(screen.queryByText('Pérez, Juan')).not.toBeInTheDocument()
  })

  it('filters by search text', async () => {
    vi.mocked(fetchMonitoreo).mockResolvedValue(mockEstudiantes)
    renderComponent()
    await waitFor(() => {
      expect(screen.getByText('Pérez, Juan')).toBeInTheDocument()
    })

    const searchInput = screen.getByPlaceholderText('Buscar por nombre o legajo...')
    await userEvent.type(searchInput, 'García')

    expect(screen.getByText('García, María')).toBeInTheDocument()
    expect(screen.queryByText('Pérez, Juan')).not.toBeInTheDocument()
  })

  it('shows empty state when no results match filters', async () => {
    vi.mocked(fetchMonitoreo).mockResolvedValue(mockEstudiantes)
    renderComponent()
    await waitFor(() => {
      expect(screen.getByText('Pérez, Juan')).toBeInTheDocument()
    })

    const searchInput = screen.getByPlaceholderText('Buscar por nombre o legajo...')
    await userEvent.type(searchInput, 'NoExiste')

    expect(
      screen.getByText('No se encontraron estudiantes'),
    ).toBeInTheDocument()
  })
})
