// The Maven phases the lesson uses, in the order they run (there are more in between).
export const PHASES = [
  { id: 'compile', label: 'compile', does: 'crea los .class' },
  { id: 'test', label: 'test', does: 'pasa las pruebas' },
  { id: 'package', label: 'package', does: 'crea el JAR' },
  { id: 'install', label: 'install', does: 'lo copia a ~/.m2' },
]
