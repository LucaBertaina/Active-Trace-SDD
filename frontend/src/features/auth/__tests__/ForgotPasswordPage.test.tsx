import { describe, it, expect, vi } from 'vitest'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { renderWithProviders } from '@/test/utils'
import ForgotPasswordPage from '@/features/auth/pages/ForgotPasswordPage'

vi.mock('@/features/auth/services/auth.api', () => ({
  authApi: {
    forgotPassword: vi.fn().mockResolvedValue({ message: 'ok' }),
  },
}))

describe('ForgotPasswordPage', () => {
  it('renders the forgot password form', () => {
    renderWithProviders(<ForgotPasswordPage />, {
      initialEntries: ['/auth/forgot-password'],
    })
    expect(screen.getByText(/restablecer contraseña/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/email/i)).toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: /enviar instrucciones/i }),
    ).toBeInTheDocument()
  })

  it('shows validation error for invalid email', async () => {
    const user = userEvent.setup()
    renderWithProviders(<ForgotPasswordPage />, {
      initialEntries: ['/auth/forgot-password'],
    })

    await user.type(screen.getByLabelText(/email/i), 'not-an-email')
    await user.click(screen.getByRole('button', { name: /enviar instrucciones/i }))

    expect(await screen.findByText(/email inválido/i)).toBeInTheDocument()
  })

  it('shows success message after submitting valid email', async () => {
    const user = userEvent.setup()
    renderWithProviders(<ForgotPasswordPage />, {
      initialEntries: ['/auth/forgot-password'],
    })

    await user.type(screen.getByLabelText(/email/i), 'test@example.com')
    await user.click(screen.getByRole('button', { name: /enviar instrucciones/i }))

    expect(
      await screen.findByText(/si el email está registrado/i),
    ).toBeInTheDocument()
  })

  it('shows link to return to login', () => {
    renderWithProviders(<ForgotPasswordPage />, {
      initialEntries: ['/auth/forgot-password'],
    })
    expect(
      screen.getByRole('link', { name: /volver al inicio de sesión/i }),
    ).toBeInTheDocument()
  })
})
