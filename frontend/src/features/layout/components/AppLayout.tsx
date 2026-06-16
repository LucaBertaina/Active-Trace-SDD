import { useState } from 'react'
import { Outlet } from 'react-router-dom'
import { Sidebar } from '@/features/layout/components/Sidebar'
import { Header } from '@/features/layout/components/Header'
import { Footer } from '@/features/layout/components/Footer'
import { useNavigation } from '@/features/layout/hooks/useNavigation'
import { Spinner } from '@/shared/components/Spinner'
import { useAuth } from '@/shared/contexts/AuthContext'

export default function AppLayout() {
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false)
  const { navItems } = useNavigation()
  const { isLoading } = useAuth()

  if (isLoading) {
    return <Spinner variant="full-page" size="lg" />
  }

  return (
    <div className="flex min-h-screen">
      <Sidebar
        items={navItems}
        mobileOpen={mobileSidebarOpen}
        onMobileClose={() => setMobileSidebarOpen(false)}
      />

      <div className="flex flex-1 flex-col md:ml-0">
        <Header onMenuToggle={() => setMobileSidebarOpen(true)} />

        <main className="flex-1 p-4 md:p-6">
          <Outlet />
        </main>

        <Footer />
      </div>
    </div>
  )
}
