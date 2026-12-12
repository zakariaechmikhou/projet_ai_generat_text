import { useState } from 'react'
import { Link } from 'react-router-dom'
import { MasteryBar, StatusBadge } from '../components/progress'
import { Card, ErrorBox, PageHeader, Spinner } from '../components/ui'
import { useAsync } from '../hooks/useAsync'
import { getChaptersProgress } from '../services/api'

export function ProgressPage() {
  const [showAll, setShowAll] = useState(false)
  const chapters = useAsync(() => getChaptersProgress(showAll), [showAll])
  const bySubject = new Map<string, NonNullable<typeof chapters.data>>()
  for (const c of chapters.data ?? []) bySubject.set(c.subject_name, [...(bySubject.get(c.subject_name) ?? []), c])

  return (
    <>
      <PageHeader
        title="Ma progression"
        subtitle="Maîtrise estimée par chapitre et notions en difficulté."
        action={
          <label className="flex items-center gap-2 text-sm text-slate-600">
            <input type="checkbox" className="accent-turquoise-500" checked={showAll} onChange={(e) => setShowAll(e.target.checked)} />
            Afficher aussi les chapitres non commencés
          </label>
        }
      />
      <ErrorBox message={chapters.error} />
      {chapters.loading ? <Spinner /> : bySubject.size === 0 ? (
        <Card><p className="text-slate-500">Aucun chapitre commencé. Génère un exercice pour démarrer ton suivi.</p></Card>
      ) : (
        <div className="space-y-6">
          {[...bySubject.entries()].map(([subject, list]) => (
            <Card key={subject} className="overflow-x-auto p-0">
              <h2 className="p-4 font-semibold text-navy-900">{subject}</h2>
              <table className="w-full text-sm">
                <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
                  <tr><th className="p-3">Chapitre</th><th className="p-3">Statut</th><th className="w-48 p-3">Maîtrise</th><th className="p-3" title="Probabilité de réussir ta prochaine question, estimée par un modèle de Machine Learning">Prochaine question (IA)</th><th className="p-3">Exercices</th><th className="p-3">Réponses justes</th><th className="p-3">Notions en difficulté</th></tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {list.map((c) => (
                    <tr key={c.chapter_id}>
                      <td className="p-3"><Link to={`/cours/chapitre/${c.chapter_id}`} className="font-medium text-navy-900 hover:text-turquoise-600">{c.position}. {c.chapter_title}</Link></td>
                      <td className="p-3"><StatusBadge status={c.status} /></td>
                      <td className="p-3"><MasteryBar value={c.mastery} /></td>
                      <td className="p-3">{c.ml_success_probability === null ? '—' : `${Math.round(c.ml_success_probability * 100)} % de réussite`}</td>
                      <td className="p-3">{c.exercises_done}</td>
                      <td className="p-3">{c.answers ? `${c.correct_answers} / ${c.answers}` : '—'}</td>
                      <td className="p-3 text-xs text-red-700">
                        {c.weak_concepts.length ? c.weak_concepts.map((w) => `${w.concept} (${Math.round(w.success_rate * 100)} %)`).join(' · ') : '—'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Card>
          ))}
        </div>
      )}
      <p className="mt-6 text-xs text-slate-400">
        La maîtrise combine tes scores (les plus récents comptent davantage) et le nombre de réponses : une seule bonne réponse ne suffit pas
        à prouver qu'une notion est acquise. Maîtrisé ≥ 70 % · En cours ≥ 40 % · À retravailler &lt; 40 %.
      </p>
      <p className="mt-2 text-xs text-slate-400">
        « Prochaine question (IA) » : probabilité estimée par un modèle de Machine Learning (Random Forest) entraîné sur les
        réponses réelles de plus de 4 000 élèves (jeu de données public ASSISTments). C'est une estimation, pas une note.
      </p>
    </>
  )
}
