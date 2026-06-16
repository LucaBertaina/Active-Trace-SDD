import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { Link } from 'react-router-dom'
import { Loader2, Shield } from 'lucide-react'
import {
  twoFactorSchema,
  type TwoFactorFormValues,
} from '@/features/auth/types/auth.schemas'
import { authApi } from '@/features/auth/services/auth.api'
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

interface TwoFactorFormProps {
  onSuccess?: () => void
}

export function TwoFactorForm({ onSuccess }: TwoFactorFormProps) {
  const [serverError, setServerError] = useState<string | null>(null)

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<TwoFactorFormValues>({
    resolver: zodResolver(twoFactorSchema),
  })

  const onSubmit = async (data: TwoFactorFormValues) => {
    setServerError(null)
    try {
      const response = await authApi.verify2fa(data.code)
      if (response.verified) {
        onSuccess?.()
      }
    } catch (error: unknown) {
      const apiError = error as { detail?: string }
      if (apiError.detail === 'invalid_code') {
        setServerError('Código inválido. Intente nuevamente.')
      } else if (apiError.detail === 'expired_code') {
        setServerError('Código expirado. Solicite un nuevo código.')
      } else {
        setServerError('Error al verificar el código. Intente nuevamente.')
      }
    }
  }

  return (
    <Card className="w-full max-w-md">
      <CardHeader className="space-y-1">
        <div className="flex justify-center mb-2">
          <Shield className="h-12 w-12 text-primary" />
        </div>
        <CardTitle className="text-2xl font-bold text-center">
          Autenticación de dos factores
        </CardTitle>
        <CardDescription className="text-center">
          Ingrese el código de 6 dígitos de su aplicación autenticadora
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
            <Label htmlFor="code">Código de verificación</Label>
            <Input
              id="code"
              type="text"
              inputMode="numeric"
              maxLength={6}
              placeholder="000000"
              disabled={isSubmitting}
              className="text-center text-2xl tracking-widest"
              {...register('code')}
              aria-invalid={!!errors.code}
            />
            {errors.code && (
              <p className="text-sm text-destructive">{errors.code.message}</p>
            )}
          </div>

          <Button type="submit" className="w-full" disabled={isSubmitting}>
            {isSubmitting ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Verificando...
              </>
            ) : (
              'Verificar'
            )}
          </Button>
        </form>
      </CardContent>
      <CardFooter className="flex justify-center">
        <Link
          to="/login"
          className="text-sm text-primary underline-offset-4 hover:underline"
        >
          Volver al inicio de sesión
        </Link>
      </CardFooter>
    </Card>
  )
}
