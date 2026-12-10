// Constantes et fonctions de style partagées (séparées des composants pour le rechargement à chaud).

export const inputClass =
  'w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-turquoise-500 focus:ring-2 focus:ring-turquoise-500/20'

export function scoreTone(percentage: number | null): 'green' | 'amber' | 'red' | 'slate' {
  if (percentage === null) return 'slate'
  return percentage >= 70 ? 'green' : percentage >= 50 ? 'amber' : 'red'
}
