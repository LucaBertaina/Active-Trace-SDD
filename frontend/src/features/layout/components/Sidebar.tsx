import { useState, useEffect } from 'react'
import { NavLink } from 'react-router-dom'
import { cn } from '@/lib/utils'
import { Button } from '@/shared/components/ui/button'
import { ScrollArea } from '@/shared/components/ui/scroll-area'
import {
  ChevronLeft,
  ChevronRight,
  PanelLeftOpen,
  PanelLeftClose,
} from 'lucide-react'
import type { NavItem } from '@/features/layout/types/navigation'
import { Logo } from '@/shared/components/Logo'

const SIDEBAR_COLLAPSED_KEY = 'trace_sidebar_collapsed'

interface SidebarProps {
  items: NavItem[]
  mobileOpen?: boolean
  onMobileClose?: () => void
}

export function Sidebar({ items, mobileOpen, onMobileClose }: SidebarProps) {
  const [collapsed, setCollapsed] = useState(() => {
    const stored = localStorage.getItem(SIDEBAR_COLLAPSED_KEY)
    return stored === 'true'
  })

  useEffect(() => {
    localStorage.setItem(SIDEBAR_COLLAPSED_KEY, String(collapsed))
  }, [collapsed])

  const toggleCollapsed = () => setCollapsed((prev) => !prev)

  return (
    <>
      {/* Mobile overlay */}
      {mobileOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/50 md:hidden"
          onClick={onMobileClose}
        />
      )}

      <aside
        className={cn(
          'fixed left-0 top-0 z-50 flex h-full flex-col sidebar-glass transition-all duration-300 md:relative md:z-0',
          collapsed ? 'w-16' : 'w-64',
          mobileOpen ? 'translate-x-0' : '-translate-x-full md:translate-x-0',
        )}
      >
        {/* Logo area */}
        <div
          className={cn(
            'flex h-16 items-center border-b px-4',
            collapsed ? 'justify-center' : 'justify-between',
          )}
        >
          {collapsed ? (
            <Button
              variant="ghost"
              size="icon"
              className="h-10 w-10 p-0 hover:bg-sidebar-accent"
              onClick={toggleCollapsed}
              title="Expandir barra lateral"
            >
              <Logo variant="icon" size={28} theme="inherit" className="text-sidebar-foreground" />
            </Button>
          ) : (
            <>
              <Logo variant="full" size={28} theme="inherit" className="text-sidebar-foreground" />
              <Button
                variant="ghost"
                size="icon"
                className="hidden md:flex text-sidebar-foreground hover:bg-sidebar-accent"
                onClick={toggleCollapsed}
                aria-label="Colapsar sidebar"
              >
                <PanelLeftClose className="h-4 w-4" />
              </Button>
            </>
          )}
        </div>

        {/* Mobile close */}
        <Button
          variant="ghost"
          size="icon"
          className="absolute right-2 top-2 md:hidden"
          onClick={onMobileClose}
          aria-label="Cerrar menú"
        >
          <ChevronLeft className="h-4 w-4" />
        </Button>

        {/* Navigation */}
        <ScrollArea className="flex-1 py-2">
          <nav className="space-y-1 px-2">
            {items.map((item) => (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.path === '/dashboard'}
                onClick={() => onMobileClose?.()}
                className={({ isActive }) =>
                  cn(
                    'flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors',
                    isActive
                      ? 'bg-sidebar-accent text-sidebar-accent-foreground'
                      : 'text-sidebar-foreground hover:bg-sidebar-accent hover:text-sidebar-accent-foreground',
                    collapsed && 'justify-center px-2',
                  )
                }
                title={collapsed ? item.label : undefined}
              >
                <item.icon className="h-5 w-5 shrink-0" />
                {!collapsed && <span>{item.label}</span>}
              </NavLink>
            ))}
          </nav>
        </ScrollArea>

        {/* Collapse footer on mobile */}
        <div className="border-t p-2 md:hidden">
          <Button
            variant="ghost"
            size="sm"
            className="w-full justify-start gap-3"
            onClick={onMobileClose}
          >
            <ChevronRight className="h-4 w-4" />
            <span>Cerrar menú</span>
          </Button>
        </div>
      </aside>
    </>
  )
}
