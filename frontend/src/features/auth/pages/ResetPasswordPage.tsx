import { ResetPasswordForm } from '@/features/auth/components/ResetPasswordForm'
import { Logo } from '@/shared/components/Logo'

export default function ResetPasswordPage() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-slate-50 to-slate-100 p-4">
      <div className="w-full max-w-md">
        <div className="mb-8 flex flex-col items-center justify-center text-center">
          <Logo variant="full" size={60} />
          <p className="mt-3 text-sm text-muted-foreground">
            Restablecer contraseña
          </p>
        </div>
        <ResetPasswordForm />
      </div>
    </div>
  )
}
