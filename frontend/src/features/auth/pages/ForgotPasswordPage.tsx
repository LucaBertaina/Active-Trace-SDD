import { ForgotPasswordForm } from '@/features/auth/components/ForgotPasswordForm'

export default function ForgotPasswordPage() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-slate-50 to-slate-100 p-4">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center">
          <h1 className="text-3xl font-bold text-primary">activia-trace</h1>
          <p className="mt-2 text-sm text-muted-foreground">
            Recuperación de contraseña
          </p>
        </div>
        <ForgotPasswordForm />
      </div>
    </div>
  )
}
