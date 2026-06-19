import { cn } from '@/lib/utils'

interface LogoProps {
  className?: string
  size?: number
  variant?: 'icon' | 'full'
  theme?: 'dark' | 'light' | 'auto' | 'inherit'
}

export function Logo({ className, size = 32, variant = 'full', theme = 'auto' }: LogoProps) {
  return (
    <div className={cn("inline-flex items-center gap-3", className)}>
      <svg
        width={size}
        height={size}
        viewBox="0 0 100 100"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="shrink-0 transition-transform duration-300 ease-out hover:scale-105"
      >
        <defs>
          {/* Main gradient for the 'A' body */}
          <linearGradient id="atrace-grad-primary" x1="0" y1="100" x2="100" y2="0">
            <stop offset="0%" stopColor="#4f46e5" /> {/* Deep Indigo */}
            <stop offset="60%" stopColor="#2563eb" /> {/* Electric Blue */}
            <stop offset="100%" stopColor="#0d9488" /> {/* Soft Teal */}
          </linearGradient>

          {/* Accent gradient for the trace line */}
          <linearGradient id="atrace-grad-accent" x1="0" y1="80" x2="100" y2="20">
            <stop offset="0%" stopColor="#0d9488" /> {/* Soft Teal */}
            <stop offset="100%" stopColor="#2563eb" /> {/* Electric Blue */}
          </linearGradient>

          {/* Glow filter for the tracer dot */}
          <filter id="tracer-glow" x="-20%" y="-20%" width="140%" height="140%">
            <feGaussianBlur stdDeviation="3" result="blur" />
            <feComposite in="SourceGraphic" in2="blur" operator="over" />
          </filter>
        </defs>

        {/* Outer subtle shield background */}
        <rect
          x="4"
          y="4"
          width="92"
          height="92"
          rx="22"
          fill="currentColor"
          fillOpacity="0.03"
          stroke="url(#atrace-grad-primary)"
          strokeWidth="2"
          className="text-primary/10 stroke-primary/20 dark:text-white/5 dark:stroke-white/10"
        />

        {/* Stylized 'A' frame */}
        <path
          d="M 28 80 L 46.5 24.5 C 48 20 52 20 53.5 24.5 L 72 80"
          stroke="url(#atrace-grad-primary)"
          strokeWidth="10"
          strokeLinecap="round"
          strokeLinejoin="round"
        />

        {/* The 'Trace' dynamic line sweeping from bottom-left to top-right */}
        <path
          d="M 16 70 C 35 70 42 48 58 48 C 72 48 78 35 84 30"
          stroke="url(#atrace-grad-accent)"
          strokeWidth="8"
          strokeLinecap="round"
          strokeLinejoin="round"
        />

        {/* Glow behind the active tracer dot */}
        <circle
          cx="84"
          cy="30"
          r="8"
          fill="#0d9488"
          fillOpacity="0.4"
          filter="url(#tracer-glow)"
        />

        {/* Active tracer dot */}
        <circle
          cx="84"
          cy="30"
          r="4.5"
          fill="#ffffff"
        />
        <circle
          cx="84"
          cy="30"
          r="4.5"
          stroke="#0d9488"
          strokeWidth="2"
        />
      </svg>

      {variant === 'full' && (
        <span className={cn(
          "font-heading text-2xl font-bold tracking-tight select-none",
          theme === 'dark' 
            ? "text-white" 
            : theme === 'light' 
              ? "text-[#0b1c30]" 
              : theme === 'inherit'
                ? ""
                : "text-foreground"
        )}>
          <span className="bg-gradient-to-r from-[#2563eb] to-[#0d9488] bg-clip-text text-transparent">A</span>
          <span>Trace</span>
        </span>
      )}
    </div>
  )
}
