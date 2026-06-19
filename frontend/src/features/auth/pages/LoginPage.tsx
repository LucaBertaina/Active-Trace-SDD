import { useCallback, useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { LoginForm } from '@/features/auth/components/LoginForm'
import { useAuth } from '@/shared/contexts/AuthContext'
import { Spinner } from '@/shared/components/Spinner'
import { Logo } from '@/shared/components/Logo'

export default function LoginPage() {
  const { isAuthenticated, isLoading } = useAuth()
  const navigate = useNavigate()
  const [initialCheckDone, setInitialCheckDone] = useState(false)

  useEffect(() => {
    if (!isLoading && !initialCheckDone) {
      setInitialCheckDone(true)
    }
  }, [isLoading, initialCheckDone])

  useEffect(() => {
    if (initialCheckDone && isAuthenticated) {
      navigate('/dashboard', { replace: true })
    }
  }, [isAuthenticated, initialCheckDone, navigate])

  const handleTwoFactorRequired = useCallback(() => {
    navigate('/auth/2fa')
  }, [navigate])

  // Only show full-page spinner during initial auth check, NOT during login
  if (!initialCheckDone && isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <Spinner variant="full-page" size="lg" />
      </div>
    )
  }

  if (isAuthenticated) {
    return null
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-slate-50 to-slate-100 p-4">
      <div className="w-full max-w-md">
        <div className="mb-8 flex flex-col items-center justify-center text-center">
          <Logo variant="full" size={60} />
          <p className="mt-3 text-sm text-muted-foreground">
            Plataforma de gestión académica
          </p>
        </div>
        <LoginForm onTwoFactorRequired={handleTwoFactorRequired} />
      </div>
    </div>
  )
}
