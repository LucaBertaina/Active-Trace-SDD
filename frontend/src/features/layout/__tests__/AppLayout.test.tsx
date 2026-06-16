import { describe, it, expect, vi } from 'vitest'
import { screen, render } from '@testing-library/react'
import { MemoryRouter, Routes, Route } from 'react-router-dom'
import { AuthProvider } from '@/shared/contexts/AuthContext'
import AppLayout from '@/features/layout/components/AppLayout'

vi.mock('@/features/auth/services/auth.api', () => ({
  authApi: {
    getSession: vi.fn().mockRejectedValue(new Error('No session')),
  },
}))

describe('AppLayout', () => {
  it('renders sidebar with navigation', async () => {
    render(
      <MemoryRouter initialEntries={['/dashboard']}>
        <AuthProvider>
          <Routes>
            <Route element={<AppLayout />}>
              <Route path="/dashboard" element={<div>Dashboard Content</div>} />
            </Route>
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    )

    // Sidebar should show the "trace" logo text
    expect(await screen.findByText('trace', { exact: true })).toBeInTheDocument()
    // The footer should render
    expect(await screen.findByText(/activia-trace v0\.1\.0/i)).toBeInTheDocument()
    // Dashboard link should be visible (no permission required)
    expect(await screen.findByText('Dashboard')).toBeInTheDocument()
  })

  it('renders dashboard content when authenticated', async () => {
    render(
      <MemoryRouter initialEntries={['/dashboard']}>
        <AuthProvider>
          <Routes>
            <Route element={<AppLayout />}>
              <Route path="/dashboard" element={<div>Dashboard Content</div>} />
            </Route>
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(await screen.findByText(/dashboard content/i)).toBeInTheDocument()
  })
})
