export interface SetupState {
  currentStep: number
  cohorte: {
    identificador: string
    nombre: string
    vigencia_desde: string
    vigencia_hasta: string
  }
  clonar: {
    origen_materia_id: string
    origen_carrera: string
    origen_cohorte: string
    destino_materia_id: string
    destino_carrera: string
    destino_cohorte: string
  }
  asignaciones: Array<{
    docente_id: string
    materia_id: string
    rol: string
    vigencia_desde: string
    vigencia_hasta: string
  }>
  programas: Array<{
    materia_id: string
    archivo?: File
  }>
  fechasEvaluacion: Array<{
    materia_id: string
    tipo: 'parcial' | 'tp' | 'coloquio'
    fecha: string
    descripcion: string
  }>
  aviso: {
    titulo: string
    cuerpo: string
    alcance: string
    cohorte_id?: string
    roles_destinatarios: string[]
    severidad: string
    vigencia_desde: string
    vigencia_hasta: string
  }
}

export type SetupAction =
  | { type: 'SET_STEP'; payload: number }
  | { type: 'NEXT_STEP' }
  | { type: 'PREV_STEP' }
  | { type: 'UPDATE_COHORTE'; payload: Partial<SetupState['cohorte']> }
  | { type: 'UPDATE_CLONAR'; payload: Partial<SetupState['clonar']> }
  | { type: 'ADD_ASIGNACION'; payload: SetupState['asignaciones'][0] }
  | { type: 'REMOVE_ASIGNACION'; payload: number }
  | { type: 'ADD_PROGRAMA'; payload: SetupState['programas'][0] }
  | { type: 'ADD_FECHA'; payload: SetupState['fechasEvaluacion'][0] }
  | { type: 'UPDATE_AVISO'; payload: Partial<SetupState['aviso']> }
  | { type: 'RESET' }

export const STEPS = [
  { id: 1, label: 'Cohorte', description: 'Crear nueva cohorte' },
  { id: 2, label: 'Clonar', description: 'Clonar equipo' },
  { id: 3, label: 'Ajustar', description: 'Ajustar asignaciones' },
  { id: 4, label: 'Programas', description: 'Subir programas' },
  { id: 5, label: 'Evaluaciones', description: 'Fechas de evaluación' },
  { id: 6, label: 'Aviso', description: 'Publicar aviso' },
]

export const initialState: SetupState = {
  currentStep: 1,
  cohorte: {
    identificador: '',
    nombre: '',
    vigencia_desde: '',
    vigencia_hasta: '',
  },
  clonar: {
    origen_materia_id: '',
    origen_carrera: '',
    origen_cohorte: '',
    destino_materia_id: '',
    destino_carrera: '',
    destino_cohorte: '',
  },
  asignaciones: [],
  programas: [],
  fechasEvaluacion: [],
  aviso: {
    titulo: '¡Bienvenidos al nuevo cuatrimestre!',
    cuerpo: 'Les damos la bienvenida al nuevo cuatrimestre. Pronto recibirán más información sobre las actividades.',
    alcance: 'cohorte',
    roles_destinatarios: ['PROFESOR', 'TUTOR', 'NEXO', 'COORDINADOR', 'ALUMNO'],
    severidad: 'info',
    vigencia_desde: '',
    vigencia_hasta: '',
  },
}

export function setupReducer(state: SetupState, action: SetupAction): SetupState {
  switch (action.type) {
    case 'SET_STEP':
      return { ...state, currentStep: action.payload }
    case 'NEXT_STEP':
      return { ...state, currentStep: Math.min(state.currentStep + 1, STEPS.length) }
    case 'PREV_STEP':
      return { ...state, currentStep: Math.max(state.currentStep - 1, 1) }
    case 'UPDATE_COHORTE':
      return { ...state, cohorte: { ...state.cohorte, ...action.payload } }
    case 'UPDATE_CLONAR':
      return { ...state, clonar: { ...state.clonar, ...action.payload } }
    case 'ADD_ASIGNACION':
      return { ...state, asignaciones: [...state.asignaciones, action.payload] }
    case 'REMOVE_ASIGNACION':
      return {
        ...state,
        asignaciones: state.asignaciones.filter((_, i) => i !== action.payload),
      }
    case 'ADD_PROGRAMA':
      return { ...state, programas: [...state.programas, action.payload] }
    case 'ADD_FECHA':
      return {
        ...state,
        fechasEvaluacion: [...state.fechasEvaluacion, action.payload],
      }
    case 'UPDATE_AVISO':
      return { ...state, aviso: { ...state.aviso, ...action.payload } }
    case 'RESET':
      return initialState
    default:
      return state
  }
}
