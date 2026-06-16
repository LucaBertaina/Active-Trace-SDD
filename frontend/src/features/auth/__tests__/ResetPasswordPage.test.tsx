import { describe, it, expect, vi } from 'vitest'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithProviders } from '@/test/utils'
import ResetPasswordPage from '@/features/auth/pages/ResetPasswordPage'

vi.mock('@/features/auth/services/auth.api', () => ({
  authApi: {
    resetPassword: vi.fn().mockResolvedValue({ message: 'ok' }),
  },
}))

describe('ResetPasswordPage', () => {
  it('renders error when no token is provided', () => {
    renderWithProviders(<ResetPasswordPage />, {
      initialEntries: ['/auth/reset-password'],
    })
    expect(screen.getByText(/enlace inválido/i)).toBeInTheDocument()
    expect(
      screen.getByRole('link', { name: /solicitar nuevo enlace/i }),
    ).toBeInTheDocument()
  })

  it('renders reset form when token is provided', () => {
    renderWithProviders(<ResetPasswordPage />, {
      initialEntries: ['/auth/reset-password?token=valid-token'],
    })
    expect(
      screen.getByRole('heading', { name: /restablecer contraseña/i }),
    ).toBeInTheDocument()
    expect(screen.getByLabelText(/^nueva contraseña/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/confirmar contraseña/i)).toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: /restablecer contraseña/i }),
    ).toBeInTheDocument()
  })

  it('shows error for short password', async () => {
    const user = userEvent.setup()
    renderWithProviders(<ResetPasswordPage />, {
      initialEntries: ['/auth/reset-password?token=valid-token'],
    })

    await user.type(screen.getByLabelText(/^nueva contraseña/i), 'short')
    await user.type(screen.getByLabelText(/confirmar contraseña/i), 'short')
    await user.click(screen.getByRole('button', { name: /restablecer contraseña/i }))

    expect(
      await screen.findByText(/la contraseña debe tener al menos 8 caracteres/i),
    ).toBeInTheDocument()
  })

  it('shows error when passwords do not match', async () => {
    const user = userEvent.setup()
    renderWithProviders(<ResetPasswordPage />, {
      initialEntries: ['/auth/reset-password?token=valid-token'],
    })

    await user.type(screen.getByLabelText(/^nueva contraseña/i), 'password123')
    await user.type(screen.getByLabelText(/confirmar contraseña/i), 'different123')
    await user.click(screen.getByRole('button', { name: /restablecer contraseña/i }))

    expect(
      await screen.findByText(/las contraseñas no coinciden/i),
    ).toBeInTheDocument()
  })

  it('shows success after successful reset', async () => {
    const user = userEvent.setup()
    renderWithProviders(<ResetPasswordPage />, {
      initialEntries: ['/auth/reset-password?token=valid-token'],
    })

    await user.type(screen.getByLabelText(/^nueva contraseña/i), 'password123')
    await user.type(screen.getByLabelText(/confirmar contraseña/i), 'password123')
    await user.click(screen.getByRole('button', { name: /restablecer contraseña/i }))

    expect(
      await screen.findByText(/contraseña restablecida exitosamente/i),
    ).toBeInTheDocument()
  })
})
