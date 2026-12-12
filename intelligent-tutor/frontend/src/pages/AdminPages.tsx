// Administration (comptes, consommation du LLM) et suivi des étudiants (administrateur ou enseignant).
import { useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { MasteryBar, StatusBadge } from '../components/progress'
import { inputClass, scoreTone } from '../components/styles'
import { Badge, Button, Card, ErrorBox, Field, PageHeader, Spinner, StatCard } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import { useAsync } from '../hooks/useAsync'
import {
  createUser,
  errorMessage,
  getLLMUsage,
  getStudentDetail,
  getStudents,
  getUsers,
  setUserPassword,
  updateUser,
} from '../services/api'
import { ROLE_LABELS, type AdminUser, type Role } from '../types/api'

const FEATURE_LABELS: Record<string, string> = {
  chat: 'Chat', exercise_generation: "Génération d'exercices", correction: 'Correction', other: 'Autre (scripts, tests)',
}
const ROLES: Role[] = ['student', 'teacher', 'admin']

const fmtDate = (d: string | null) => (d ? new Date(d).toLocaleDateString('fr-FR') : '—')
const fmtScore = (s: number | null) => (s === null ? '—' : `${s} %`)

// ======================= Administration : comptes =======================

type Panel = { kind: 'create' } | { kind: 'edit'; user: AdminUser } | { kind: 'password'; user: AdminUser } | null

export function AdminPage() {
  const { user: me } = useAuth()
  const users = useAsync(getUsers)
  const usage = useAsync(getLLMUsage)
  const [panel, setPanel] = useState<Panel>(null)
  const [roleFilter, setRoleFilter] = useState<Role | ''>('')
  const [search, setSearch] = useState('')
  const [notice, setNotice] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)

  const done = (message: string) => {
    setPanel(null)
    setNotice(message)
    setActionError(null)
    users.reload()
  }

  async function toggleActive(u: AdminUser) {
    const verb = u.is_active ? 'désactiver' : 'réactiver'
    if (!window.confirm(`Voulez-vous ${verb} le compte de ${u.full_name} ?`)) return
    try {
      await updateUser(u.id, { is_active: !u.is_active })
      done(`Compte de ${u.full_name} ${u.is_active ? 'désactivé' : 'réactivé'}.`)
    } catch (e) {
      setActionError(errorMessage(e))
    }
  }

  const q = search.trim().toLowerCase()
  const list = (users.data ?? []).filter(
    (u) => (!roleFilter || u.role === roleFilter) && (!q || u.full_name.toLowerCase().includes(q) || u.email.includes(q)),
  )
  const totalTokens = usage.data?.reduce((s, u) => s + u.prompt_tokens + u.completion_tokens, 0) ?? 0
  const count = (r: Role) => users.data?.filter((u) => u.role === r).length ?? 0

  return (
    <>
      <PageHeader
        title="Administration"
        subtitle="Comptes, rôles, mots de passe et consommation du service d'IA."
        action={
          <div className="flex gap-2">
            <Link to="/suivi"><Button variant="ghost">📋 Suivi des étudiants</Button></Link>
            <Button onClick={() => setPanel({ kind: 'create' })}>＋ Nouveau compte</Button>
          </div>
        }
      />
      <ErrorBox message={users.error ?? usage.error ?? actionError} />
      {notice && (
        <div className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700" role="status">
          {notice}
        </div>
      )}

      <div className="mb-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Comptes" value={users.data?.length ?? '—'} hint={`${users.data?.filter((u) => !u.is_active).length ?? 0} désactivé(s)`} />
        <StatCard label="Étudiants" value={count('student')} />
        <StatCard label="Enseignants" value={count('teacher')} />
        <StatCard label="Tokens LLM consommés" value={totalTokens.toLocaleString('fr-FR')} />
      </div>

      {panel?.kind === 'create' && <CreateUserForm onCancel={() => setPanel(null)} onDone={(u) => done(`Compte créé : ${u.email} (${ROLE_LABELS[u.role]}).`)} />}
      {panel?.kind === 'edit' && (
        <EditUserForm key={panel.user.id} user={panel.user} isMe={panel.user.id === me?.id} onCancel={() => setPanel(null)}
                      onDone={(u) => done(`Compte de ${u.full_name} modifié.`)} />
      )}
      {panel?.kind === 'password' && (
        <PasswordForm key={panel.user.id} user={panel.user} onCancel={() => setPanel(null)}
                      onDone={() => done(`Nouveau mot de passe enregistré pour ${panel.user.full_name}. Communique-le-lui de façon sûre.`)} />
      )}

      <Card className="mb-6 overflow-x-auto p-0">
        <div className="flex flex-wrap items-center justify-between gap-3 p-4">
          <h2 className="font-semibold text-navy-900">Comptes ({list.length})</h2>
          <div className="flex flex-wrap gap-2">
            <div className="w-56"><input className={inputClass} placeholder="Rechercher (nom, email)…" value={search} onChange={(e) => setSearch(e.target.value)} /></div>
            <div className="w-44">
              <select className={inputClass} value={roleFilter} onChange={(e) => setRoleFilter(e.target.value as Role | '')}>
                <option value="">Tous les rôles</option>
                {ROLES.map((r) => <option key={r} value={r}>{ROLE_LABELS[r]}</option>)}
              </select>
            </div>
          </div>
        </div>
        {users.loading ? <div className="p-4"><Spinner /></div> : (
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
              <tr>
                <th className="p-3">Nom</th><th className="p-3">Email</th><th className="p-3">Rôle</th><th className="p-3">État</th>
                <th className="p-3">Tentatives</th><th className="p-3">Score moyen</th><th className="p-3">Inscription</th><th className="p-3">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {list.map((u) => (
                <tr key={u.id} className={u.is_active ? '' : 'bg-slate-50 text-slate-400'}>
                  <td className="p-3 font-medium">{u.full_name}{u.id === me?.id && <span className="ml-1 text-xs text-slate-400">(vous)</span>}</td>
                  <td className="p-3 text-slate-600">{u.email}</td>
                  <td className="p-3">{ROLE_LABELS[u.role]}</td>
                  <td className="p-3">{u.is_active ? <Badge tone="green">Actif</Badge> : <Badge tone="red">Désactivé</Badge>}</td>
                  <td className="p-3">{u.role === 'student' ? u.attempts : '—'}</td>
                  <td className="p-3">{u.role === 'student' ? <Badge tone={scoreTone(u.average_score)}>{fmtScore(u.average_score)}</Badge> : '—'}</td>
                  <td className="p-3 text-slate-500">{fmtDate(u.created_at)}</td>
                  <td className="p-3">
                    <div className="flex flex-wrap gap-1">
                      <SmallButton onClick={() => setPanel({ kind: 'edit', user: u })}>✏️ Modifier</SmallButton>
                      <SmallButton onClick={() => setPanel({ kind: 'password', user: u })}>🔑 Mot de passe</SmallButton>
                      {u.id !== me?.id && (
                        <SmallButton onClick={() => toggleActive(u)}>{u.is_active ? '⛔ Désactiver' : '✅ Réactiver'}</SmallButton>
                      )}
                      {u.role === 'student' && <Link to={`/suivi/${u.id}`}><SmallButton>📈 Résultats</SmallButton></Link>}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>

      <Card className="overflow-x-auto p-0">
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
      <p className="mt-4 text-xs text-slate-400">
        Les mots de passe ne sont jamais affichés : seule leur empreinte (Argon2) est stockée. L'administrateur peut seulement en définir un nouveau.
        Un compte n'est jamais supprimé : il est désactivé (connexion refusée, historique conservé).
      </p>
    </>
  )
}

function SmallButton(props: React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return <button type="button" className="rounded-md border border-slate-300 bg-white px-2 py-1 text-xs font-medium text-navy-900 hover:bg-slate-50" {...props} />
}

function FormCard({ title, error, onSubmit, onCancel, busy, children }: {
  title: string; error: string | null; onSubmit: (e: FormEvent) => void; onCancel: () => void; busy: boolean; children: React.ReactNode
}) {
  return (
    <Card className="mb-6 border-turquoise-500/40">
      <form onSubmit={onSubmit} className="space-y-4">
        <h2 className="font-semibold text-navy-900">{title}</h2>
        <ErrorBox message={error} />
        <div className="grid gap-4 md:grid-cols-2">{children}</div>
        <div className="flex gap-2">
          <Button type="submit" disabled={busy}>{busy ? 'Enregistrement…' : 'Enregistrer'}</Button>
          <Button type="button" variant="ghost" onClick={onCancel}>Annuler</Button>
        </div>
      </form>
    </Card>
  )
}

function useSubmit<T>(action: () => Promise<T>, onDone: (value: T) => void) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  async function submit(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      onDone(await action())
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }
  return { busy, error, submit }
}

function CreateUserForm({ onCancel, onDone }: { onCancel: () => void; onDone: (u: AdminUser) => void }) {
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState<Role>('student')
  const { busy, error, submit } = useSubmit(() => createUser({ full_name: fullName, email, password, role }), onDone)
  return (
    <FormCard title="Nouveau compte" error={error} onSubmit={submit} onCancel={onCancel} busy={busy}>
      <Field label="Nom complet"><input className={inputClass} required minLength={2} value={fullName} onChange={(e) => setFullName(e.target.value)} /></Field>
      <Field label="Email"><input className={inputClass} type="email" required value={email} onChange={(e) => setEmail(e.target.value)} /></Field>
      <Field label="Mot de passe provisoire (8 caractères min., une lettre et un chiffre)">
        <input className={inputClass} type="password" required minLength={8} autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} />
      </Field>
      <Field label="Rôle">
        <select className={inputClass} value={role} onChange={(e) => setRole(e.target.value as Role)}>
          {ROLES.map((r) => <option key={r} value={r}>{ROLE_LABELS[r]}</option>)}
        </select>
      </Field>
    </FormCard>
  )
}

function EditUserForm({ user, isMe, onCancel, onDone }: { user: AdminUser; isMe: boolean; onCancel: () => void; onDone: (u: AdminUser) => void }) {
  const [fullName, setFullName] = useState(user.full_name)
  const [email, setEmail] = useState(user.email)
  const [role, setRole] = useState<Role>(user.role)
  const { busy, error, submit } = useSubmit(
    // seuls les champs modifiés sont envoyés
    () => updateUser(user.id, {
      ...(fullName !== user.full_name && { full_name: fullName }),
      ...(email !== user.email && { email }),
      ...(role !== user.role && { role }),
    }),
    onDone,
  )
  return (
    <FormCard title={`Modifier le compte de ${user.full_name}`} error={error} onSubmit={submit} onCancel={onCancel} busy={busy}>
      <Field label="Nom complet"><input className={inputClass} required minLength={2} value={fullName} onChange={(e) => setFullName(e.target.value)} /></Field>
      <Field label="Email"><input className={inputClass} type="email" required value={email} onChange={(e) => setEmail(e.target.value)} /></Field>
      <Field label={isMe ? 'Rôle (vous ne pouvez pas retirer votre propre rôle admin)' : 'Rôle'}>
        <select className={inputClass} value={role} disabled={isMe} onChange={(e) => setRole(e.target.value as Role)}>
          {ROLES.map((r) => <option key={r} value={r}>{ROLE_LABELS[r]}</option>)}
        </select>
      </Field>
    </FormCard>
  )
}

function PasswordForm({ user, onCancel, onDone }: { user: AdminUser; onCancel: () => void; onDone: () => void }) {
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const { busy, error, submit } = useSubmit(async () => {
    if (password !== confirm) throw new Error('mismatch')
    await setUserPassword(user.id, password)
  }, onDone)
  const mismatch = confirm.length > 0 && password !== confirm
  return (
    <FormCard title={`Nouveau mot de passe pour ${user.full_name} (${user.email})`}
              error={mismatch ? 'Les deux mots de passe sont différents.' : error} onSubmit={submit} onCancel={onCancel} busy={busy || mismatch}>
      <Field label="Nouveau mot de passe (8 caractères min., une lettre et un chiffre)">
        <input className={inputClass} type="password" required minLength={8} autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} />
      </Field>
      <Field label="Confirmer le mot de passe">
        <input className={inputClass} type="password" required minLength={8} autoComplete="new-password" value={confirm} onChange={(e) => setConfirm(e.target.value)} />
      </Field>
    </FormCard>
  )
}

// ======================= Suivi des étudiants (admin + enseignant) =======================

export function StudentsPage() {
  const students = useAsync(getStudents)
  const [search, setSearch] = useState('')
  const q = search.trim().toLowerCase()
  const list = (students.data ?? []).filter((s) => !q || s.full_name.toLowerCase().includes(q) || s.email.includes(q))
  const active = (students.data ?? []).filter((s) => s.attempts > 0)
  const classAverage = active.length ? Math.round(active.reduce((t, s) => t + (s.average_score ?? 0), 0) / active.length * 10) / 10 : null

  return (
    <>
      <PageHeader title="Suivi des étudiants" subtitle="Scores, activité et progression de chaque étudiant." />
      <ErrorBox message={students.error} />
      <div className="mb-6 grid gap-4 sm:grid-cols-3">
        <StatCard label="Étudiants" value={students.data?.length ?? '—'} />
        <StatCard label="Étudiants actifs" value={active.length} hint="au moins un exercice corrigé" />
        <StatCard label="Moyenne de la classe" value={fmtScore(classAverage)} hint="moyenne des scores moyens" />
      </div>
      <Card className="overflow-x-auto p-0">
        <div className="flex flex-wrap items-center justify-between gap-3 p-4">
          <h2 className="font-semibold text-navy-900">Étudiants ({list.length})</h2>
          <div className="w-64"><input className={inputClass} placeholder="Rechercher (nom, email)…" value={search} onChange={(e) => setSearch(e.target.value)} /></div>
        </div>
        {students.loading ? <div className="p-4"><Spinner /></div> : (
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
              <tr><th className="p-3">Nom</th><th className="p-3">Email</th><th className="p-3">Tentatives</th><th className="p-3">Score moyen</th><th className="p-3">Dernière activité</th><th className="p-3">État</th><th className="p-3"></th></tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {list.map((s) => (
                <tr key={s.id}>
                  <td className="p-3 font-medium text-navy-900">{s.full_name}</td>
                  <td className="p-3 text-slate-600">{s.email}</td>
                  <td className="p-3">{s.attempts}</td>
                  <td className="p-3"><Badge tone={scoreTone(s.average_score)}>{fmtScore(s.average_score)}</Badge></td>
                  <td className="p-3 text-slate-500">{fmtDate(s.last_activity)}</td>
                  <td className="p-3">{s.is_active ? <Badge tone="green">Actif</Badge> : <Badge tone="red">Désactivé</Badge>}</td>
                  <td className="p-3"><Link to={`/suivi/${s.id}`}><Button variant="ghost" className="px-3 py-1 text-xs">Voir la fiche →</Button></Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </>
  )
}

export function StudentDetailPage() {
  const { studentId = '' } = useParams()
  const detail = useAsync(() => getStudentDetail(studentId), [studentId])
  const d = detail.data
  if (detail.loading) return <Spinner label="Chargement de la fiche…" />
  if (!d) return <ErrorBox message={detail.error ?? 'Étudiant introuvable'} />
  const p = d.overview
  const chartData = p.timeline.map((t, i) => ({ name: `#${i + 1}`, score: t.percentage, label: t.exercise_title }))

  return (
    <>
      <PageHeader
        title={d.student.full_name}
        subtitle={`${d.student.email} · inscrit le ${fmtDate(d.student.created_at)}${d.student.is_active ? '' : ' · compte désactivé'}`}
        action={<Link to="/suivi"><Button variant="ghost">← Tous les étudiants</Button></Link>}
      />
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Score moyen" value={fmtScore(p.average_score)} hint={`${p.attempts} tentative(s)`} />
        <StatCard label="Exercices réalisés" value={p.exercises_done} hint={`${p.answers} réponse(s) corrigée(s)`} />
        <StatCard label="Chapitres commencés" value={p.chapters_started} />
        <StatCard label="Chapitres maîtrisés" value={p.chapters_mastered} hint="maîtrise ≥ 70 %" />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-5">
        <Card className="lg:col-span-3">
          <h2 className="mb-4 font-semibold text-navy-900">Évolution des notes</h2>
          {chartData.length === 0 ? <p className="text-sm text-slate-500">Aucun exercice corrigé pour l'instant.</p> : (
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
          <h2 className="mb-4 font-semibold text-navy-900">Par matière</h2>
          <ul className="space-y-3">
            {p.subjects.map((s) => (
              <li key={s.subject_id}>
                <div className="mb-1 flex justify-between text-sm">
                  <span className="font-medium text-navy-900">{s.subject_name}</span>
                  <span className="text-xs text-slate-400">{s.chapters_started}/{s.chapters_total} · {s.chapters_mastered} maîtrisé(s)</span>
                </div>
                <MasteryBar value={s.mastery} />
              </li>
            ))}
          </ul>
        </Card>
      </div>

      <Card className="mt-6 overflow-x-auto p-0">
        <h2 className="p-4 font-semibold text-navy-900">Progression par chapitre</h2>
        {d.chapters.length === 0 ? <p className="px-4 pb-4 text-sm text-slate-500">Aucun chapitre commencé.</p> : (
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
              <tr><th className="p-3">Chapitre</th><th className="p-3">Statut</th><th className="w-44 p-3">Maîtrise</th><th className="p-3">Prochaine question (IA)</th><th className="p-3">Réponses justes</th><th className="p-3">Notions en difficulté</th></tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {d.chapters.map((c) => (
                <tr key={c.chapter_id}>
                  <td className="p-3"><span className="text-xs text-slate-400">{c.subject_name}</span><br />{c.position}. {c.chapter_title}</td>
                  <td className="p-3"><StatusBadge status={c.status} /></td>
                  <td className="p-3"><MasteryBar value={c.mastery} /></td>
                  <td className="p-3">{c.ml_success_probability === null ? '—' : `${Math.round(c.ml_success_probability * 100)} %`}</td>
                  <td className="p-3">{c.answers ? `${c.correct_answers} / ${c.answers}` : '—'}</td>
                  <td className="p-3 text-xs text-red-700">
                    {c.weak_concepts.length ? c.weak_concepts.map((w) => `${w.concept} (${Math.round(w.success_rate * 100)} %)`).join(' · ') : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>

      <Card className="mt-6 overflow-x-auto p-0">
        <h2 className="p-4 font-semibold text-navy-900">Tentatives (les plus récentes d'abord)</h2>
        {p.timeline.length === 0 ? <p className="px-4 pb-4 text-sm text-slate-500">Aucune tentative.</p> : (
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
              <tr><th className="p-3">Date</th><th className="p-3">Exercice</th><th className="p-3">Chapitre</th><th className="p-3">Note</th><th className="p-3"></th></tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {[...p.timeline].reverse().map((t) => (
                <tr key={t.attempt_id}>
                  <td className="p-3 text-slate-500">{new Date(t.submitted_at).toLocaleString('fr-FR')}</td>
                  <td className="p-3">{t.exercise_title}</td>
                  <td className="p-3 text-slate-600">{t.chapter_title}</td>
                  <td className="p-3"><Badge tone={scoreTone(t.percentage)}>{t.percentage} %</Badge></td>
                  <td className="p-3"><Link to={`/suivi/tentatives/${t.attempt_id}`} className="text-sm font-medium text-turquoise-600 hover:underline">Voir la correction →</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
      <p className="mt-4 text-xs text-slate-400">
        Les 20 dernières tentatives sont affichées. « Prochaine question (IA) » : probabilité estimée par le modèle Random Forest (ASSISTments) ; c'est une estimation, pas une note.
      </p>
    </>
  )
}
