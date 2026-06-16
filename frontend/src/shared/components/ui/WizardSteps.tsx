import { cn } from '@/lib/utils'
import { Check } from 'lucide-react'

interface Step {
  id: number
  label: string
  description?: string
}

interface WizardStepsProps {
  steps: Step[]
  currentStep: number
  className?: string
}

export function WizardSteps({ steps, currentStep, className }: WizardStepsProps) {
  return (
    <nav aria-label="Progreso" className={cn('w-full', className)}>
      <ol className="flex items-center">
        {steps.map((step, index) => {
          const isCompleted = currentStep > step.id
          const isCurrent = currentStep === step.id
          const isLast = index === steps.length - 1

          return (
            <li
              key={step.id}
              className={cn(
                'flex items-center',
                !isLast && 'flex-1',
              )}
            >
              <div className="flex flex-col items-center">
                <div
                  className={cn(
                    'flex h-10 w-10 items-center justify-center rounded-full border-2 text-sm font-semibold transition-colors',
                    isCompleted &&
                      'border-primary bg-primary text-primary-foreground',
                    isCurrent &&
                      'border-primary text-primary',
                    !isCompleted &&
                      !isCurrent &&
                      'border-muted-foreground/30 text-muted-foreground/50',
                  )}
                >
                  {isCompleted ? (
                    <Check className="h-5 w-5" />
                  ) : (
                    <span>{step.id}</span>
                  )}
                </div>
                <div className="mt-2 text-center">
                  <p
                    className={cn(
                      'text-xs font-medium',
                      isCurrent
                        ? 'text-foreground'
                        : 'text-muted-foreground/70',
                    )}
                  >
                    {step.label}
                  </p>
                  {step.description && (
                    <p className="text-[10px] text-muted-foreground/50">
                      {step.description}
                    </p>
                  )}
                </div>
              </div>
              {!isLast && (
                <div
                  className={cn(
                    'mx-4 mt-0 h-0.5 flex-1 self-start',
                    isCompleted
                      ? 'bg-primary'
                      : 'bg-muted-foreground/20',
                  )}
                  style={{ marginTop: '1.25rem' }}
                />
              )}
            </li>
          )
        })}
      </ol>
    </nav>
  )
}
