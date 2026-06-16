import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Routes, Route } from 'react-router-dom'
import { renderWithProviders } from '@/test/utils'
import LoginPage from '@/features/auth/pages/LoginPage'
import ForgotPasswordPage from '@/features/auth/pages/ForgotPasswordPage'

// Create mock references before vi.mock hoists
const mockAuthApi = vi.hoisted(() => ({
  login: vi.fn(),
  getSession: vi.fn(),
  forgotPassword: vi.fn().mockResolvedValue({ message: 'ok' }),
}))

vi.mock('@/features/auth/services/auth.api', () => ({
  authApi: mockAuthApi,
}))

describe('LoginPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    // Restore default behavior for tests that don't set their own
    mockAuthApi.login.mockResolvedValue(undefined)
    mockAuthApi.getSession.mockResolvedValue(undefined)
  })

  it('renders the login form with email and password fields', () => {
    renderWithProviders(<LoginPage />, { initialEntries: ['/login'] })
    expect(screen.getByLabelText(/email/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/contraseña/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /iniciar sesión/i })).toBeInTheDocument()
  })

  it('shows validation error for invalid email', async () => {
    const user = userEvent.setup()
    renderWithProviders(<LoginPage />, { initialEntries: ['/login'] })

    await user.type(screen.getByLabelText(/email/i), 'not-an-email')
    await user.type(screen.getByLabelText(/contraseña/i), 'password123')
    await user.click(screen.getByRole('button', { name: /iniciar sesión/i }))

    expect(await screen.findByText(/email inválido/i)).toBeInTheDocument()
  })

  it('shows validation error for empty fields', async () => {
    const user = userEvent.setup()
    renderWithProviders(<LoginPage />, { initialEntries: ['/login'] })

    await user.click(screen.getByRole('button', { name: /iniciar sesión/i }))

    expect(await screen.findByText(/el email es requerido/i)).toBeInTheDocument()
    expect(await screen.findByText(/la contraseña es requerida/i)).toBeInTheDocument()
  })

  it('shows forgot password link', () => {
    renderWithProviders(<LoginPage />, { initialEntries: ['/login'] })
    expect(screen.getByRole('link', { name: /olvidaste/i })).toBeInTheDocument()
  })

  it('navigates to forgot password page on link click', async () => {
    const user = userEvent.setup()
    renderWithProviders(
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/auth/forgot-password" element={<ForgotPasswordPage />} />
      </Routes>,
      { initialEntries: ['/login'] },
    )

    await user.click(screen.getByRole('link', { name: /restablecer/i }))

    // Should navigate and render the forgot password form
    expect(await screen.findByText(/recuperación de contraseña/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/email/i)).toBeInTheDocument()
  })

  it('shows server error on failed login', async () => {
    mockAuthApi.login.mockRejectedValueOnce({
      detail: 'invalid_credentials',
    })

    const user = userEvent.setup()
    renderWithProviders(<LoginPage />, { initialEntries: ['/login'] })

    await user.type(screen.getByLabelText(/email/i), 'test@example.com')
    await user.type(screen.getByLabelText(/contraseña/i), 'wrong-password')
    await user.click(screen.getByRole('button', { name: /iniciar sesión/i }))

    expect(await screen.findByText(/credenciales inválidas/i)).toBeInTheDocument()
  })
})
