import { useNavigate } from 'react-router-dom'
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from '@/shared/components/ui/card'
import { Button } from '@/shared/components/ui/button'
import { Progress } from '@/shared/components/ui/progress'
import { WizardSteps } from '@/shared/components/ui/WizardSteps'
import { ConfirmDialog } from '@/shared/components/ui/ConfirmDialog'
import { STEPS } from '@/features/coordinacion/setup-cuatrimestre/types'
import { useSetupCuatrimestre } from '@/features/coordinacion/setup-cuatrimestre/hooks/useSetupCuatrimestre'
import { StepCrearCohorte } from './StepCrearCohorte'
import { StepClonarEquipo } from './StepClonarEquipo'
import { StepAjustarAsignaciones } from './StepAjustarAsignaciones'
import { StepSubirProgramas } from './StepSubirProgramas'
import { StepFechasEvaluacion } from './StepFechasEvaluacion'
import { StepPublicarAviso } from './StepPublicarAviso'
import { useState } from 'react'
import { toast } from 'sonner'

export function SetupWizard() {
  const navigate = useNavigate()
  const { state, dispatch, currentStep, nextStep, prevStep, reset } = useSetupCuatrimestre()
  const [showCancelConfirm, setShowCancelConfirm] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)

  const handleCancel = () => {
    setShowCancelConfirm(true)
  }

  const confirmCancel = () => {
    reset()
    setShowCancelConfirm(false)
    navigate('/coordinacion')
  }

  const handleNext = async () => {
    setIsSubmitting(true)
    try {
      // Simulate API call for each step
      await new Promise((resolve) => setTimeout(resolve, 500))
      nextStep()
      toast.success(`Paso ${currentStep} completado`)
    } catch {
      toast.error(`Error al completar el paso ${currentStep}`)
    } finally {
      setIsSubmitting(false)
    }
  }

  const handleFinish = async () => {
    setIsSubmitting(true)
    try {
      await new Promise((resolve) => setTimeout(resolve, 500))
      toast.success('Setup completado exitosamente')
      reset()
      navigate('/coordinacion')
    } catch {
      toast.error('Error al completar el setup')
    } finally {
      setIsSubmitting(false)
    }
  }

  const renderStep = () => {
    switch (currentStep) {
      case 1:
        return (
          <StepCrearCohorte
            cohorte={state.cohorte}
            onUpdate={(data) => dispatch({ type: 'UPDATE_COHORTE', payload: data })}
          />
        )
      case 2:
        return (
          <StepClonarEquipo
            clonar={state.clonar}
            onUpdate={(data) => dispatch({ type: 'UPDATE_CLONAR', payload: data })}
          />
        )
      case 3:
        return (
          <StepAjustarAsignaciones
            asignaciones={state.asignaciones}
            onAdd={(a) => dispatch({ type: 'ADD_ASIGNACION', payload: a })}
            onRemove={(i) => dispatch({ type: 'REMOVE_ASIGNACION', payload: i })}
          />
        )
      case 4:
        return (
          <StepSubirProgramas
            programas={state.programas}
            onAdd={(p) => dispatch({ type: 'ADD_PROGRAMA', payload: p })}
          />
        )
      case 5:
        return (
          <StepFechasEvaluacion
            fechas={state.fechasEvaluacion}
            onAdd={(f) => dispatch({ type: 'ADD_FECHA', payload: f })}
          />
        )
      case 6:
        return (
          <StepPublicarAviso
            aviso={state.aviso}
            cohorteNombre={state.cohorte.nombre}
            onUpdate={(data) => dispatch({ type: 'UPDATE_AVISO', payload: data })}
          />
        )
      default:
        return null
    }
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Setup de Cuatrimestre</h1>
        <p className="text-sm text-muted-foreground">
          Configurá un nuevo período académico paso a paso
        </p>
      </div>

      <WizardSteps steps={STEPS} currentStep={currentStep} />

      <Progress value={(currentStep / STEPS.length) * 100} className="h-2" />

      <Card>
        <CardHeader>
          <CardTitle>
            Paso {currentStep}: {STEPS[currentStep - 1]?.label}
          </CardTitle>
          <CardDescription>
            {STEPS[currentStep - 1]?.description}
          </CardDescription>
        </CardHeader>
        <CardContent>{renderStep()}</CardContent>
        <CardFooter className="flex justify-between">
          <div className="flex gap-2">
            {currentStep > 1 && (
              <Button variant="outline" onClick={prevStep} disabled={isSubmitting}>
                Anterior
              </Button>
            )}
            <Button variant="ghost" onClick={handleCancel} disabled={isSubmitting}>
              Cancelar
            </Button>
          </div>
          {currentStep < STEPS.length ? (
            <Button onClick={handleNext} disabled={isSubmitting}>
              {isSubmitting ? 'Guardando...' : 'Siguiente'}
            </Button>
          ) : (
            <Button onClick={handleFinish} disabled={isSubmitting}>
              {isSubmitting ? 'Publicando...' : 'Finalizar'}
            </Button>
          )}
        </CardFooter>
      </Card>

      <ConfirmDialog
        open={showCancelConfirm}
        onOpenChange={setShowCancelConfirm}
        title="Cancelar setup"
        description="¿Estás seguro de cancelar el setup? Los datos guardados permanecerán en el sistema."
        confirmLabel="Cancelar setup"
        variant="destructive"
        onConfirm={confirmCancel}
      />
    </div>
  )
}
