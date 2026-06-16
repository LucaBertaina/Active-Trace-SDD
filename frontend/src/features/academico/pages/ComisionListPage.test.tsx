import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import { render } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import ComisionListPage from './ComisionListPage'

// Mock the service
vi.mock('@/features/academico/services/academico-service', () => ({
  fetchMisComisiones: vi.fn(),
}))

import { fetchMisComisiones } from '@/features/academico/services/academico-service'

const mockComisiones = [
  {
    materia_id: '1',
    materia_nombre: 'Matemática I',
    cohorte: '2025',
    cantidad_alumnos: 32,
    actividades_aprobadas: 5,
    total_actividades: 10,
    rol: 'PROFESOR',
    estado: 'activo',
  },
  {
    materia_id: '2',
    materia_nombre: 'Física I',
    cohorte: '2025',
    cantidad_alumnos: 28,
    actividades_aprobadas: 7,
    total_actividades: 10,
    rol: 'PROFESOR',
    estado: 'activo',
  },
]

function renderPage() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
    },
  })
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={['/academico']}>
        <Routes>
          <Route path="/academico" element={<ComisionListPage />} />
          <Route path="/academico/:materiaId" element={<div>Comisión detail</div>} />
          <Route path="/dashboard" element={<div>Dashboard</div>} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

describe('ComisionListPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('shows placeholder data while loading', async () => {
    vi.mocked(fetchMisComisiones).mockReturnValue(new Promise(() => {}))
    renderPage()
    // With placeholderData, TanStack Query never sets isLoading=true
    // Instead it shows placeholder comisiones immediately
    await waitFor(() => {
      expect(screen.getByText('Matemática I')).toBeInTheDocument()
      expect(screen.getByText('Física I')).toBeInTheDocument()
    })
  })

  it('shows empty state when no comisiones', async () => {
    vi.mocked(fetchMisComisiones).mockResolvedValue([])
    renderPage()
    await waitFor(() => {
      expect(screen.getByText('No tenés comisiones asignadas')).toBeInTheDocument()
    })
  })

  it('shows list of comisiones', async () => {
    vi.mocked(fetchMisComisiones).mockResolvedValue(mockComisiones)
    renderPage()
    await waitFor(() => {
      expect(screen.getByText('Matemática I')).toBeInTheDocument()
      expect(screen.getByText('Física I')).toBeInTheDocument()
    })
  })

  it('filters comisiones by name', async () => {
    vi.mocked(fetchMisComisiones).mockResolvedValue(mockComisiones)
    renderPage()
    await waitFor(() => {
      expect(screen.getByText('Matemática I')).toBeInTheDocument()
    })

    const input = screen.getByPlaceholderText('Filtrar por nombre de materia...')
    await userEvent.type(input, 'Física')

    expect(screen.getByText('Física I')).toBeInTheDocument()
    expect(screen.queryByText('Matemática I')).not.toBeInTheDocument()
  })

  it('shows error state on failure', async () => {
    vi.mocked(fetchMisComisiones).mockRejectedValue(new Error('Error de red'))
    renderPage()
    await waitFor(() => {
      expect(screen.getByText('Error al cargar comisiones')).toBeInTheDocument()
    })
  })
})
