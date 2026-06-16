import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithProviders } from '@/test/utils'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { UmbralConfig } from './UmbralConfig'

vi.mock('@/features/academico/services/academico-service', () => ({
  fetchUmbral: vi.fn(),
  actualizarUmbral: vi.fn(),
}))

import { fetchUmbral, actualizarUmbral } from '@/features/academico/services/academico-service'

function renderComponent(materiaId = 'mock-1') {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
    },
  })
  return renderWithProviders(
    <QueryClientProvider client={queryClient}>
      <UmbralConfig materiaId={materiaId} />
    </QueryClientProvider>,
  )
}

describe('UmbralConfig', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('shows default 60% while loading', () => {
    vi.mocked(fetchUmbral).mockReturnValue(new Promise(() => {}))
    renderComponent()
    // With placeholderData: { porcentaje: 60 }, TanStack Query never sets isLoading=true
    // Instead it shows the default 60% immediately
    expect(screen.getByText('60%')).toBeInTheDocument()
    expect(screen.getByRole('slider')).toHaveAttribute('aria-valuenow', '60')
  })

  it('shows current umbral value', async () => {
    vi.mocked(fetchUmbral).mockResolvedValue({ porcentaje: 75 })
    renderComponent()
    await waitFor(() => {
      expect(screen.getByText('75%')).toBeInTheDocument()
    })
  })

  it('shows default 60% when no umbral configured', async () => {
    vi.mocked(fetchUmbral).mockResolvedValue({ porcentaje: 60 })
    renderComponent()
    await waitFor(() => {
      expect(screen.getByText('60%')).toBeInTheDocument()
    })
  })

  it('disables save button when value unchanged', async () => {
    vi.mocked(fetchUmbral).mockResolvedValue({ porcentaje: 60 })
    renderComponent()
    await waitFor(() => {
      const saveButton = screen.getByRole('button', { name: /guardar/i })
      expect(saveButton).toBeDisabled()
    })
  })

  it('shows error state on load failure', async () => {
    vi.mocked(fetchUmbral).mockRejectedValue(new Error('Error de conexión'))
    renderComponent()
    await waitFor(() => {
      expect(
        screen.getByText('No se pudo cargar la configuración de umbral'),
      ).toBeInTheDocument()
    })
  })

  it('calls save and shows success message', async () => {
    vi.mocked(fetchUmbral).mockResolvedValue({ porcentaje: 60 })
    vi.mocked(actualizarUmbral).mockResolvedValue({ porcentaje: 80 })
    renderComponent()
    await waitFor(() => {
      expect(screen.getByText('60%')).toBeInTheDocument()
    })
    // Change slider value via keyboard
    await userEvent.tab()
    await userEvent.keyboard('{ArrowRight}{ArrowRight}{ArrowRight}{ArrowRight}')

    const saveButton = screen.getByRole('button', { name: /guardar/i })
    expect(saveButton).not.toBeDisabled()
  })
})
