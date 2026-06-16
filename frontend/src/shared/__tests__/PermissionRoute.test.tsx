import { describe, it, expect, vi } from 'vitest'
import { screen, render } from '@testing-library/react'
import { Routes, Route, MemoryRouter } from 'react-router-dom'
import { AuthProvider } from '@/shared/contexts/AuthContext'
import { PermissionRoute } from '@/shared/components/PermissionRoute'

vi.mock('@/features/auth/services/auth.api', () => ({
  authApi: {
    getSession: vi.fn().mockRejectedValue(new Error('No session')),
  },
}))

describe('PermissionRoute', () => {
  it('redirects to login when not authenticated', async () => {
    render(
      <MemoryRouter initialEntries={['/admin']}>
        <AuthProvider>
          <Routes>
            <Route element={<PermissionRoute permission="admin:access" />}>
              <Route path="/admin" element={<div>Admin Content</div>} />
            </Route>
            <Route path="/login" element={<div>Login Page</div>} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(await screen.findByText(/login page/i)).toBeInTheDocument()
  })
})
