// Composants de progression partagés par le tableau de bord et la page « Ma progression ».
import { Link } from 'react-router-dom'
import { STATUS_LABELS, type ChapterStatus, type Recommendation } from '../types/api'
import { Badge, Button } from './ui'

const STATUS_TONES: Record<ChapterStatus, 'slate' | 'red' | 'amber' | 'green'> = {
  non_commence: 'slate',
  a_retravailler: 'red',
  en_cours: 'amber',
  maitrise: 'green',
}

export function StatusBadge({ status }: { status: ChapterStatus }) {
  return <Badge tone={STATUS_TONES[status]}>{STATUS_LABELS[status]}</Badge>
}

/** Barre de maîtrise 0–100 %, colorée selon les seuils (40 % et 70 %). */
export function MasteryBar({ value }: { value: number | null }) {
  const pct = value === null ? 0 : Math.round(value * 100)
  const color = value === null ? 'bg-slate-200' : value >= 0.7 ? 'bg-emerald-500' : value >= 0.4 ? 'bg-amber-400' : 'bg-red-400'
  return (
    <div className="flex items-center gap-2" title="Maîtrise estimée">
      <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-100">
        <div className={`h-full rounded-full ${color}`} style={{ width: `${pct}%` }} />
      </div>
      <span className="w-10 text-right text-xs font-semibold text-slate-600">{value === null ? '—' : `${pct} %`}</span>
    </div>
  )
}

export function RecommendationItem({ rec, onDone }: { rec: Recommendation; onDone: (id: string) => void }) {
  return (
    <li className="rounded-xl border border-slate-200 p-3">
      <p className="text-sm text-slate-700">{rec.reason}</p>
      <div className="mt-2 flex flex-wrap gap-2">
        <Link to={`/exercices/nouveau?subject=${rec.subject_slug}&chapter=${rec.chapter_slug}`}>
          <Button className="px-3 py-1 text-xs">✨ S'entraîner</Button>
        </Link>
        <Link to={`/cours/chapitre/${rec.chapter_id}`}>
          <Button variant="ghost" className="px-3 py-1 text-xs">📚 Revoir le cours</Button>
        </Link>
        <Button variant="ghost" className="ml-auto px-3 py-1 text-xs" onClick={() => onDone(rec.id)}>
          ✓ Fait
        </Button>
      </div>
    </li>
  )
}
