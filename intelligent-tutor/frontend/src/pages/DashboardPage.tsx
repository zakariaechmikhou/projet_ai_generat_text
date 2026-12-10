import { Link } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Badge, Button, Card, ErrorBox, PageHeader, Spinner, StatCard } from '../components/ui'
import { scoreTone } from '../components/styles'
import { useAuth } from '../context/AuthContext'
import { useAsync } from '../hooks/useAsync'
import { getConversations, getExercises } from '../services/api'
import { DIFFICULTY_LABELS } from '../types/api'

export function DashboardPage() {
  const { user } = useAuth()
  const exercises = useAsync(getExercises)
  const conversations = useAsync(getConversations)

  const list = exercises.data ?? []
  const attempted = list.filter((e) => e.best_percentage !== null)
  const average = attempted.length
    ? Math.round(attempted.reduce((s, e) => s + (e.best_percentage ?? 0), 0) / attempted.length)
    : null
  const chartData = [...attempted]
    .reverse()
    .slice(-10)
    .map((e, i) => ({ name: `#${i + 1}`, score: e.best_percentage, title: e.title }))

  return (
    <>
      <PageHeader
        title={`Bonjour ${user?.full_name.split(' ')[0] ?? ''} 👋`}
        subtitle="Voici où tu en es dans ton apprentissage."
        action={
          <Link to="/exercices/nouveau">
            <Button>✨ Nouvel exercice</Button>
          </Link>
        }
      />
      <ErrorBox message={exercises.error ?? conversations.error} />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Exercices générés" value={list.length} />
        <StatCard label="Exercices réalisés" value={attempted.length} hint={`${list.reduce((s, e) => s + e.attempt_count, 0)} tentative(s)`} />
        <StatCard label="Score moyen" value={average === null ? '—' : `${average} %`} hint="meilleure tentative par exercice" />
        <StatCard label="Conversations" value={conversations.data?.length ?? 0} />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-5">
        <Card className="lg:col-span-3">
          <h2 className="mb-4 font-semibold text-navy-900">Évolution des scores (10 derniers exercices)</h2>
          {exercises.loading ? (
            <Spinner />
          ) : chartData.length === 0 ? (
            <p className="text-sm text-slate-500">Réalise un premier exercice pour voir ta progression.</p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="name" />
                  <YAxis domain={[0, 100]} unit="%" />
                  <Tooltip formatter={(v) => [`${v} %`, 'Score']} labelFormatter={(_, p) => p?.[0]?.payload?.title ?? ''} />
                  <Bar dataKey="score" fill="#14b8a6" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card className="lg:col-span-2">
          <h2 className="mb-4 font-semibold text-navy-900">Derniers exercices</h2>
          {exercises.loading ? (
            <Spinner />
          ) : list.length === 0 ? (
            <p className="text-sm text-slate-500">Aucun exercice pour l'instant.</p>
          ) : (
            <ul className="divide-y divide-slate-100">
              {list.slice(0, 5).map((e) => (
                <li key={e.id} className="py-2">
                  <Link to={`/exercices/${e.id}`} className="flex items-center justify-between gap-2 hover:text-turquoise-600">
                    <span className="truncate text-sm">{e.title}</span>
                    <Badge tone={scoreTone(e.best_percentage)}>
                      {e.best_percentage === null ? DIFFICULTY_LABELS[e.difficulty] : `${e.best_percentage} %`}
                    </Badge>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
      <p className="mt-6 text-xs text-slate-400">
        Le suivi détaillé par matière et par chapitre, ainsi que les recommandations, arrivent dans une prochaine version.
      </p>
    </>
  )
}
