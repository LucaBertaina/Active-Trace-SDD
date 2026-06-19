import { useNavigate } from 'react-router-dom'
import { TwoFactorForm } from '@/features/auth/components/TwoFactorForm'
import { Logo } from '@/shared/components/Logo'

export default function TwoFactorPage() {
  const navigate = useNavigate()

  const handleSuccess = () => {
    navigate('/dashboard', { replace: true })
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-slate-50 to-slate-100 p-4">
      <div className="w-full max-w-md">
        <div className="mb-8 flex flex-col items-center justify-center text-center">
          <Logo variant="full" size={60} />
          <p className="mt-3 text-sm text-muted-foreground">
            Verificación de dos factores
          </p>
        </div>
        <TwoFactorForm onSuccess={handleSuccess} />
      </div>
    </div>
  )
}
