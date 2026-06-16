import { describe, it, expect, vi } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import { Routes, Route, MemoryRouter } from 'react-router-dom'
import { render } from '@testing-library/react'
import { AuthProvider } from '@/shared/contexts/AuthContext'
import { ProtectedRoute } from '@/shared/components/ProtectedRoute'

// Mock the auth API immediately before any imports
vi.mock('@/features/auth/services/auth.api', () => ({
  authApi: {
    getSession: vi.fn().mockRejectedValue(new Error('No session')),
  },
}))

function renderWithRouter(initialEntries: string[]) {
  return render(
    <MemoryRouter initialEntries={initialEntries}>
      <AuthProvider>
        <Routes>
          <Route element={<ProtectedRoute />}>
            <Route path="/dashboard" element={<div>Dashboard Content</div>} />
          </Route>
          <Route path="/login" element={<div>Login Page</div>} />
        </Routes>
      </AuthProvider>
    </MemoryRouter>,
  )
}

describe('ProtectedRoute', () => {
  it('redirects to login when not authenticated', async () => {
    renderWithRouter(['/dashboard'])

    // Should redirect to login since no session exists
    expect(await screen.findByText(/login page/i)).toBeInTheDocument()
  })

  it('does not render protected content when not authenticated', async () => {
    renderWithRouter(['/dashboard'])

    await waitFor(() => {
      expect(screen.queryByText(/dashboard content/i)).not.toBeInTheDocument()
    })
  })
})
