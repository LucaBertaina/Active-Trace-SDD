import { describe, it, expect, vi } from 'vitest'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithProviders } from '@/test/utils'
import TwoFactorPage from '@/features/auth/pages/TwoFactorPage'

// Mock authApi to avoid actual API calls
vi.mock('@/features/auth/services/auth.api', () => ({
  authApi: {
    verify2fa: vi.fn(),
  },
}))

describe('TwoFactorPage', () => {
  it('renders the 2FA form with code input', () => {
    renderWithProviders(<TwoFactorPage />, { initialEntries: ['/auth/2fa'] })
    expect(screen.getByText(/autenticación de dos factores/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/código de verificación/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /verificar/i })).toBeInTheDocument()
  })

  it('shows validation error for incomplete code', async () => {
    const user = userEvent.setup()
    renderWithProviders(<TwoFactorPage />, { initialEntries: ['/auth/2fa'] })

    await user.type(screen.getByLabelText(/código de verificación/i), '123')
    await user.click(screen.getByRole('button', { name: /verificar/i }))

    expect(await screen.findByText(/el código debe tener 6 dígitos/i)).toBeInTheDocument()
  })

  it('shows validation error for non-numeric code', async () => {
    const user = userEvent.setup()
    renderWithProviders(<TwoFactorPage />, { initialEntries: ['/auth/2fa'] })

    const input = screen.getByLabelText(/código de verificación/i)
    await user.type(input, 'abcdef')
    await user.click(screen.getByRole('button', { name: /verificar/i }))

    expect(await screen.findByText(/el código debe ser numérico/i)).toBeInTheDocument()
  })

  it('shows back to login link', () => {
    renderWithProviders(<TwoFactorPage />, { initialEntries: ['/auth/2fa'] })
    expect(screen.getByRole('link', { name: /volver al inicio de sesión/i })).toBeInTheDocument()
  })
})
