import { Link } from 'react-router-dom'
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { MasteryBar, RecommendationItem, StatusBadge } from '../components/progress'
import { Button, Card, ErrorBox, PageHeader, Spinner, StatCard } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { useAsync } from '../hooks/useAsync'
import { errorMessage, getProgress, getRecommendations, markRecommendationDone } from '../services/api'
import { useState } from 'react'

export function DashboardPage() {
  const { user } = useAuth()
  const progress = useAsync(getProgress)
  const recs = useAsync(getRecommendations)
  const [actionError, setActionError] = useState<string | null>(null)

  const p = progress.data
  const chartData = (p?.timeline ?? []).map((pt, i) => ({
    name: `#${i + 1}`,
    score: pt.percentage,
    label: `${pt.exercise_title} — ${new Date(pt.submitted_at).toLocaleDateString('fr-FR')}`,
  }))

  async function done(id: string) {
    try {
      await markRecommendationDone(id)
      recs.setData((list) => (list ?? []).filter((r) => r.id !== id))
    } catch (e) {
      setActionError(errorMessage(e))
    }
  }

  return (
    <>
      <PageHeader
        title={`Bonjour ${user?.full_name.split(' ')[0] ?? ''} 👋`}
        subtitle="Voici où tu en es dans ton apprentissage."
        action={<Link to="/exercices/nouveau"><Button>✨ Nouvel exercice</Button></Link>}
      />
      <ErrorBox message={progress.error ?? recs.error ?? actionError} />

      {progress.loading || !p ? (
        <Spinner label="Calcul de ta progression…" />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard label="Score moyen" value={p.average_score === null ? '—' : `${p.average_score} %`} hint={`${p.attempts} tentative(s)`} />
            <StatCard label="Exercices réalisés" value={p.exercises_done} hint={`${p.answers} réponse(s) corrigée(s)`} />
            <StatCard label="Chapitres commencés" value={p.chapters_started} hint="sur 25" />
            <StatCard label="Chapitres maîtrisés" value={p.chapters_mastered} hint="maîtrise ≥ 70 %" />
          </div>

          <div className="mt-6 grid gap-6 lg:grid-cols-5">
            <Card className="lg:col-span-3">
              <h2 className="mb-4 font-semibold text-navy-900">Évolution des notes</h2>
              {chartData.length === 0 ? (
                <p className="text-sm text-slate-500">Réalise un premier exercice pour voir ta progression.</p>
              ) : (
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={chartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="name" />
                      <YAxis domain={[0, 100]} unit="%" />
                      <Tooltip formatter={(v) => [`${v} %`, 'Score']} labelFormatter={(_, pl) => pl?.[0]?.payload?.label ?? ''} />
                      <Line type="monotone" dataKey="score" stroke="#14b8a6" strokeWidth={3} dot={{ r: 4 }} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              )}
            </Card>

            <Card className="lg:col-span-2">
              <h2 className="mb-4 font-semibold text-navy-900">Progression par matière</h2>
              <ul className="space-y-3">
                {p.subjects.map((s) => (
                  <li key={s.subject_id}>
                    <div className="mb-1 flex justify-between text-sm">
                      <span className="font-medium text-navy-900">{s.subject_name}</span>
                      <span className="text-xs text-slate-400">{s.chapters_started}/{s.chapters_total} chapitres · {s.chapters_mastered} maîtrisé(s)</span>
                    </div>
                    <MasteryBar value={s.mastery} />
                  </li>
                ))}
              </ul>
            </Card>
          </div>

          <div className="mt-6 grid gap-6 lg:grid-cols-2">
            <Card>
              <h2 className="mb-3 font-semibold text-navy-900">🎯 Recommandations</h2>
              {recs.loading ? <Spinner /> : !recs.data?.length ? (
                <p className="text-sm text-slate-500">Aucune recommandation pour l'instant : continue à t'entraîner !</p>
              ) : (
                <ul className="space-y-3">{recs.data.map((r) => <RecommendationItem key={r.id} rec={r} onDone={done} />)}</ul>
              )}
            </Card>
            <Card>
              <h2 className="mb-3 font-semibold text-navy-900">Chapitres à travailler</h2>
              {p.to_improve.length === 0 ? (
                <p className="text-sm text-slate-500">{p.chapters_started ? 'Aucun chapitre en difficulté. Bravo !' : 'Commence un chapitre pour le voir apparaître ici.'}</p>
              ) : (
                <ul className="space-y-3">
                  {p.to_improve.slice(0, 5).map((c) => (
                    <li key={c.chapter_id}>
                      <div className="mb-1 flex items-center justify-between gap-2 text-sm">
                        <Link to={`/cours/chapitre/${c.chapter_id}`} className="truncate font-medium text-navy-900 hover:text-turquoise-600">{c.chapter_title}</Link>
                        <StatusBadge status={c.status} />
                      </div>
                      <MasteryBar value={c.mastery} />
                    </li>
                  ))}
                </ul>
              )}
              {p.mastered.length > 0 && (
                <p className="mt-4 text-sm text-emerald-700">✅ Maîtrisés : {p.mastered.map((c) => c.chapter_title).join(', ')}</p>
              )}
              <Link to="/progression" className="mt-4 inline-block text-sm text-turquoise-600 hover:underline">Voir le détail par chapitre →</Link>
            </Card>
          </div>
        </>
      )}
    </>
  )
}
