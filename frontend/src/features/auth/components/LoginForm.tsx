import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { Link } from 'react-router-dom'
import { Loader2 } from 'lucide-react'
import { loginSchema, type LoginFormValues } from '@/features/auth/types/auth.schemas'
import { useAuth } from '@/shared/contexts/AuthContext'
import { useRedirectParam } from '@/features/auth/hooks/useRedirectParam'
import { Button } from '@/shared/components/ui/button'
import { Input } from '@/shared/components/ui/input'
import { Label } from '@/shared/components/ui/label'
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@/shared/components/ui/card'

interface LoginFormProps {
  onTwoFactorRequired?: () => void
  defaultRedirect?: string
}

export function LoginForm({ onTwoFactorRequired, defaultRedirect = '/dashboard' }: LoginFormProps) {
  const { login } = useAuth()
  const { getRedirect } = useRedirectParam()
  const [serverError, setServerError] = useState<string | null>(null)

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
  })

  const onSubmit = async (data: LoginFormValues) => {
    setServerError(null)
    try {
      await login(data.email, data.password)
      // Login succeeded — redirect happens via AuthContext effect or here
      const redirectTo = getRedirect() || defaultRedirect
      window.location.href = redirectTo
    } catch (error: unknown) {
      const apiError = error as { detail?: string; message?: string }
      if (apiError.detail === '2fa_required') {
        onTwoFactorRequired?.()
        return
      }
      if (apiError.detail === 'invalid_credentials') {
        setServerError('Credenciales inválidas')
      } else if (apiError.detail === 'account_locked') {
        setServerError('Cuenta bloqueada. Contacte al administrador.')
      } else if (apiError.message) {
        setServerError(apiError.message)
      } else {
        setServerError('Error del servidor. Intente nuevamente.')
      }
    }
  }

  return (
    <Card className="w-full max-w-md">
      <CardHeader className="space-y-1">
        <CardTitle className="text-2xl font-bold text-center">Iniciar Sesión</CardTitle>
        <CardDescription className="text-center">
          Ingrese sus credenciales para acceder al sistema
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
          {serverError && (
            <div className="rounded-md bg-destructive/10 p-3 text-sm text-destructive">
              {serverError}
            </div>
          )}

          <div className="space-y-2">
            <Label htmlFor="email">Email</Label>
            <Input
              id="email"
              type="email"
              placeholder="nombre@ejemplo.com"
              disabled={isSubmitting}
              {...register('email')}
              aria-invalid={!!errors.email}
            />
            {errors.email && (
              <p className="text-sm text-destructive">{errors.email.message}</p>
            )}
          </div>

          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <Label htmlFor="password">Contraseña</Label>
              <Link
                to="/auth/forgot-password"
                className="text-sm text-primary underline-offset-4 hover:underline"
              >
                ¿Olvidaste tu contraseña?
              </Link>
            </div>
            <Input
              id="password"
              type="password"
              placeholder="••••••••"
              disabled={isSubmitting}
              {...register('password')}
              aria-invalid={!!errors.password}
            />
            {errors.password && (
              <p className="text-sm text-destructive">{errors.password.message}</p>
            )}
          </div>

          <Button type="submit" className="w-full" disabled={isSubmitting}>
            {isSubmitting ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Ingresando...
              </>
            ) : (
              'Iniciar Sesión'
            )}
          </Button>
        </form>
      </CardContent>
      <CardFooter className="flex justify-center">
        <p className="text-sm text-muted-foreground">
          ¿Olvidaste tu contraseña?{' '}
          <Link
            to="/auth/forgot-password"
            className="text-primary underline-offset-4 hover:underline"
          >
            Restablecer
          </Link>
        </p>
      </CardFooter>
    </Card>
  )
}
