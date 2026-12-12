import { Card, PageHeader } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { ROLE_LABELS } from '../types/api'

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
