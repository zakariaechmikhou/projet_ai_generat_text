import { Card, ErrorBox, PageHeader, Spinner } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { useAsync } from '../hooks/useAsync'
import { getLLMUsage, getUsers } from '../services/api'

const ROLE_LABELS = { student: 'Étudiant', teacher: 'Enseignant', admin: 'Administrateur' } as const
const FEATURE_LABELS: Record<string, string> = {
  chat: 'Chat', exercise_generation: "Génération d'exercices", correction: 'Correction', other: 'Autre (scripts, tests)',
}

export function ProfilePage() {
  const { user } = useAuth()
  if (!user) return null
  return (
    <>
      <PageHeader title="Mon profil" />
      <Card className="max-w-xl">
        <dl className="divide-y divide-slate-100 text-sm">
          {[
            ['Nom', user.full_name],
            ['Email', user.email],
            ['Rôle', ROLE_LABELS[user.role]],
            ['Langue', user.locale === 'fr' ? 'Français' : user.locale],
            ['Inscrit le', new Date(user.created_at).toLocaleDateString('fr-FR')],
          ].map(([k, v]) => (
            <div key={k} className="flex justify-between py-3">
              <dt className="text-slate-500">{k}</dt>
              <dd className="font-medium text-navy-900">{v}</dd>
            </div>
          ))}
        </dl>
      </Card>
      <p className="mt-4 max-w-xl text-xs text-slate-400">
        Tes questions et réponses sont envoyées à un service d'IA externe (NVIDIA) pour produire les explications et les corrections.
        Évite d'y écrire des informations personnelles.
      </p>
    </>
  )
}

export function AdminPage() {
  const users = useAsync(getUsers)
  const usage = useAsync(getLLMUsage)
  const totalTokens = usage.data?.reduce((s, u) => s + u.prompt_tokens + u.completion_tokens, 0) ?? 0
  return (
    <>
      <PageHeader title="Administration" subtitle="Comptes et consommation du service d'IA." />
      <ErrorBox message={users.error ?? usage.error} />
      <Card className="mb-6 overflow-x-auto p-0">
        <h2 className="p-4 font-semibold text-navy-900">Consommation du LLM ({totalTokens.toLocaleString('fr-FR')} tokens au total)</h2>
        {usage.loading ? <div className="p-4"><Spinner /></div> : (
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
              <tr><th className="p-3">Fonctionnalité</th><th className="p-3">Modèle</th><th className="p-3">Appels</th><th className="p-3">Échecs</th><th className="p-3">Tokens</th><th className="p-3">Latence moy.</th></tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {usage.data?.map((u) => (
                <tr key={`${u.feature}-${u.model}`}>
                  <td className="p-3">{FEATURE_LABELS[u.feature] ?? u.feature}</td>
                  <td className="p-3 text-xs text-slate-500">{u.model.split('/').pop()}</td>
                  <td className="p-3">{u.calls}</td>
                  <td className="p-3">{u.failures}</td>
                  <td className="p-3">{(u.prompt_tokens + u.completion_tokens).toLocaleString('fr-FR')}</td>
                  <td className="p-3">{u.avg_latency_s ?? '—'} s</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
      <Card className="overflow-x-auto p-0">
        <h2 className="p-4 font-semibold text-navy-900">Comptes ({users.data?.length ?? 0})</h2>
        {users.loading ? <div className="p-4"><Spinner /></div> : (
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
              <tr><th className="p-3">Nom</th><th className="p-3">Email</th><th className="p-3">Rôle</th><th className="p-3">Inscription</th></tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.data?.map((u) => (
                <tr key={u.id}>
                  <td className="p-3">{u.full_name}</td>
                  <td className="p-3 text-slate-600">{u.email}</td>
                  <td className="p-3">{ROLE_LABELS[u.role]}</td>
                  <td className="p-3 text-slate-500">{new Date(u.created_at).toLocaleDateString('fr-FR')}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </>
  )
}
