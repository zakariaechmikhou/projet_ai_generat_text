import { useMemo, useState, type FormEvent } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { Markdown } from '../components/Markdown'
import { Badge, Button, Card, ErrorBox, Field, PageHeader, Spinner } from '../components/ui'
import { inputClass, scoreTone } from '../components/styles'
import { useAsync } from '../hooks/useAsync'
import { errorMessage, generateExercise, getChapters, getCorrection, getExercise, getExercises, getStudentAttempt, getSubjects, submitExercise } from '../services/api'
import {
  DIFFICULTY_LABELS,
  TYPE_LABELS,
  type Difficulty,
  type QuestionResult,
  type QuestionType,
  type SubmissionAnswer,
} from '../types/api'

// ======================= Génération =======================

export function GeneratorPage() {
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const subjects = useAsync(getSubjects)
  const [subject, setSubject] = useState(params.get('subject') ?? '')
  const [chapter, setChapter] = useState(params.get('chapter') ?? '')
  const [difficulty, setDifficulty] = useState<Difficulty>('medium')
  const [type, setType] = useState<QuestionType>('mcq')
  const [count, setCount] = useState(3)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const subjectId = subjects.data?.find((s) => s.slug === subject)?.id
  const chapters = useAsync(() => (subjectId ? getChapters(subjectId) : Promise.resolve([])), [subjectId])

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      const ex = await generateExercise({ subject, chapter, difficulty, exercise_type: type, n_questions: count })
      navigate(`/exercices/${ex.id}`)
    } catch (err) {
      setError(errorMessage(err))
      setBusy(false)
    }
  }

  return (
    <>
      <PageHeader title="Générer un exercice" subtitle="Les questions sont rédigées à partir du cours du chapitre choisi." />
      <Card className="max-w-2xl">
        <form onSubmit={onSubmit} className="space-y-4">
          <ErrorBox message={error ?? subjects.error} />
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Matière">
              <select className={inputClass} required value={subject} onChange={(e) => { setSubject(e.target.value); setChapter('') }}>
                <option value="">Choisir…</option>
                {subjects.data?.map((s) => <option key={s.id} value={s.slug}>{s.name}</option>)}
              </select>
            </Field>
            <Field label="Chapitre">
              <select className={inputClass} required value={chapter} onChange={(e) => setChapter(e.target.value)} disabled={!subject}>
                <option value="">Choisir…</option>
                {chapters.data?.map((c) => <option key={c.id} value={c.slug}>{c.position}. {c.title}</option>)}
              </select>
            </Field>
            <Field label="Niveau">
              <select className={inputClass} value={difficulty} onChange={(e) => setDifficulty(e.target.value as Difficulty)}>
                {(Object.keys(DIFFICULTY_LABELS) as Difficulty[]).map((d) => <option key={d} value={d}>{DIFFICULTY_LABELS[d]}</option>)}
              </select>
            </Field>
            <Field label="Type">
              <select className={inputClass} value={type} onChange={(e) => setType(e.target.value as QuestionType)}>
                {(Object.keys(TYPE_LABELS) as QuestionType[]).map((t) => <option key={t} value={t}>{TYPE_LABELS[t]}</option>)}
              </select>
            </Field>
            <Field label={`Nombre de questions : ${count}`}>
              <input type="range" min={1} max={10} value={count} onChange={(e) => setCount(Number(e.target.value))} className="w-full accent-turquoise-500" />
            </Field>
          </div>
          <Button type="submit" disabled={busy || !subject || !chapter}>
            {busy ? 'Génération en cours…' : '✨ Générer'}
          </Button>
          {busy && <Spinner label="Le tuteur rédige tes questions à partir du cours (10 à 30 secondes)…" />}
        </form>
      </Card>
    </>
  )
}

// ======================= Résolution =======================

export function ExercisePage() {
  const { exerciseId = '' } = useParams()
  const navigate = useNavigate()
  const exercise = useAsync(() => getExercise(exerciseId), [exerciseId])
  const [choices, setChoices] = useState<Record<string, string[]>>({})
  const [texts, setTexts] = useState<Record<string, string>>({})
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [startedAt] = useState(() => new Date().toISOString())

  const ex = exercise.data
  const answered = useMemo(
    () => ex?.questions.filter((q) => (q.question_type === 'mcq' ? (choices[q.id]?.length ?? 0) > 0 : (texts[q.id] ?? '').trim())).length ?? 0,
    [ex, choices, texts],
  )

  function toggle(qid: string, cid: string) {
    setChoices((c) => {
      const current = c[qid] ?? []
      return { ...c, [qid]: current.includes(cid) ? current.filter((x) => x !== cid) : [...current, cid] }
    })
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    if (!ex) return
    if (answered < ex.questions.length && !confirm(`Tu n'as répondu qu'à ${answered} question(s) sur ${ex.questions.length}. Soumettre quand même ?`)) return
    setBusy(true)
    setError(null)
    const answers: SubmissionAnswer[] = ex.questions.map((q) =>
      q.question_type === 'mcq' ? { question_id: q.id, choice_ids: choices[q.id] ?? [] } : { question_id: q.id, text: texts[q.id] ?? '' },
    )
    try {
      const result = await submitExercise(ex.id, answers, startedAt)
      navigate(`/correction/${result.attempt_id}`)
    } catch (err) {
      setError(errorMessage(err))
      setBusy(false)
    }
  }

  if (exercise.loading) return <Spinner label="Chargement de l'exercice…" />
  if (!ex) return <ErrorBox message={exercise.error ?? 'Exercice introuvable'} />

  return (
    <>
      <PageHeader
        title={ex.title}
        subtitle={`${ex.chapter_title} · ${DIFFICULTY_LABELS[ex.difficulty]} · ${ex.questions.length} question(s) · ${ex.total_points} point(s)`}
      />
      <form onSubmit={onSubmit} className="space-y-4">
        {ex.questions.map((q) => (
          <Card key={q.id}>
            <div className="mb-3 flex flex-wrap items-center gap-2">
              <span className="font-semibold text-navy-900">Question {q.position}</span>
              {q.skill && <Badge tone="turquoise">{q.skill}</Badge>}
              <span className="ml-auto text-xs text-slate-400">{q.max_points} pt</span>
            </div>
            <Markdown>{q.statement}</Markdown>
            {q.question_type === 'mcq' ? (
              <div className="mt-3 space-y-2">
                <p className="text-xs text-slate-400">Une ou plusieurs réponses possibles.</p>
                {q.choices?.map((c) => {
                  const checked = choices[q.id]?.includes(c.id) ?? false
                  return (
                    <label key={c.id} className={`flex cursor-pointer items-start gap-3 rounded-lg border p-3 text-sm ${checked ? 'border-turquoise-500 bg-turquoise-500/5' : 'border-slate-200 hover:bg-slate-50'}`}>
                      <input type="checkbox" className="mt-0.5 accent-turquoise-500" checked={checked} onChange={() => toggle(q.id, c.id)} />
                      <span><strong className="mr-1">{c.id}.</strong>{c.text}</span>
                    </label>
                  )
                })}
              </div>
            ) : (
              <textarea
                className={`${inputClass} mt-3 min-h-40`}
                placeholder="Rédige ta réponse…"
                maxLength={10000}
                value={texts[q.id] ?? ''}
                onChange={(e) => setTexts((t) => ({ ...t, [q.id]: e.target.value }))}
              />
            )}
          </Card>
        ))}
        <ErrorBox message={error} />
        <div className="flex flex-wrap items-center gap-4">
          <Button type="submit" disabled={busy}>{busy ? 'Correction en cours…' : 'Soumettre mes réponses'}</Button>
          <span className="text-sm text-slate-500">{answered} / {ex.questions.length} répondue(s)</span>
          {busy && <Spinner label={ex.exercise_type === 'open' ? 'Correction détaillée par le tuteur (jusqu’à 30 s par question)…' : 'Correction…'} />}
        </div>
      </form>
    </>
  )
}

// ======================= Correction =======================

function ResultCard({ r, staff = false }: { r: QuestionResult; staff?: boolean }) {
  const q = r.question
  return (
    <Card className={r.is_correct ? 'border-emerald-200' : 'border-red-200'}>
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <span className="text-lg">{r.is_correct ? '✅' : '❌'}</span>
        <span className="font-semibold text-navy-900">Question {q.position}</span>
        {q.skill && <Badge tone="turquoise">{q.skill}</Badge>}
        <Badge tone={r.is_correct ? 'green' : 'red'}>{r.score} / {r.max_points} pt</Badge>
        <span className="ml-auto text-xs text-slate-400">{r.grader === 'llm' ? 'corrigé par le tuteur IA' : 'correction automatique'}</span>
      </div>
      <Markdown>{q.statement}</Markdown>

      {q.question_type === 'mcq' ? (
        <ul className="mt-3 space-y-1.5">
          {q.choices?.map((c) => {
            const isRight = q.correct_answer.choice_ids?.includes(c.id)
            const chosen = r.answer.choice_ids?.includes(c.id)
            return (
              <li key={c.id} className={`rounded-lg border p-2 text-sm ${isRight ? 'border-emerald-300 bg-emerald-50' : chosen ? 'border-red-300 bg-red-50' : 'border-slate-100'}`}>
                <strong className="mr-1">{c.id}.</strong>{c.text}
                {isRight && <span className="ml-2 text-xs font-semibold text-emerald-700">bonne réponse</span>}
                {chosen && !isRight && <span className="ml-2 text-xs font-semibold text-red-700">{staff ? "choix de l'étudiant" : 'ton choix'}</span>}
              </li>
            )
          })}
        </ul>
      ) : (
        <div className="mt-3 space-y-3">
          <div>
            <p className="text-xs font-semibold uppercase text-slate-400">{staff ? "Réponse de l'étudiant" : 'Ta réponse'}</p>
            <p className="whitespace-pre-wrap rounded-lg bg-slate-50 p-3 text-sm">{r.answer.text || <em>(pas de réponse)</em>}</p>
          </div>
          {r.criteria_scores && (
            <div>
              <p className="mb-1 text-xs font-semibold uppercase text-slate-400">Barème</p>
              <ul className="space-y-1.5">
                {r.criteria_scores.map((c) => (
                  <li key={c.criterion} className="rounded-lg border border-slate-100 p-2 text-sm">
                    <div className="flex justify-between gap-2"><strong>{c.criterion}</strong><span>{c.awarded} / {c.max}</span></div>
                    {c.justification && <p className="text-slate-500">{c.justification}</p>}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {r.errors.length > 0 && (
        <ul className="mt-3 list-inside list-disc text-sm text-red-700">
          {r.errors.map((e) => <li key={e}>{e}</li>)}
        </ul>
      )}
      <div className="mt-3 rounded-lg bg-navy-900/5 p-3 text-sm">
        <p className="mb-1 font-semibold text-navy-900">💬 Commentaire</p>
        <Markdown>{r.feedback}</Markdown>
        {r.improvement && <p className="mt-2"><strong>🎯 Pour progresser :</strong> {r.improvement}</p>}
      </div>
      {q.question_type === 'open' && q.correct_answer.text && (
        <details className="mt-3 text-sm">
          <summary className="cursor-pointer font-semibold text-turquoise-600">Voir la réponse de référence</summary>
          <div className="mt-2 rounded-lg bg-slate-50 p-3"><Markdown>{q.correct_answer.text}</Markdown></div>
        </details>
      )}
      {q.references && q.references.length > 0 && (
        <p className="mt-2 text-xs text-slate-400">📚 Cours : {q.references.map((ref) => ref.section).join(' · ')}</p>
      )}
    </Card>
  )
}

/** `staff` : vue enseignant / administrateur d'une tentative d'étudiant (lecture seule). */
export function CorrectionPage({ staff = false }: { staff?: boolean }) {
  const { attemptId = '' } = useParams()
  const navigate = useNavigate()
  const result = useAsync(() => (staff ? getStudentAttempt(attemptId) : getCorrection(attemptId)), [attemptId, staff])
  const r = result.data
  if (result.loading) return <Spinner label="Chargement de la correction…" />
  if (!r) return <ErrorBox message={result.error ?? 'Correction introuvable'} />

  return (
    <>
      <PageHeader
        title="Correction"
        subtitle={r.exercise_title}
        action={staff
          ? <Button variant="ghost" onClick={() => navigate(-1)}>← Retour à la fiche</Button>
          : <Link to={`/exercices/${r.exercise_id}`}><Button variant="ghost">↻ Refaire l'exercice</Button></Link>}
      />
      <Card className="mb-6 flex flex-wrap items-center gap-6">
        <div>
          <p className="text-sm text-slate-500">Note</p>
          <p className="text-4xl font-bold text-navy-900">{r.total_score} <span className="text-xl text-slate-400">/ {r.max_score}</span></p>
        </div>
        <Badge tone={scoreTone(r.percentage)}>{r.percentage} %</Badge>
        <p className="text-sm text-slate-500">{r.results.filter((x) => x.is_correct).length} question(s) réussie(s) sur {r.results.length}</p>
      </Card>
      <div className="space-y-4">{r.results.map((x) => <ResultCard key={x.question.id} r={x} staff={staff} />)}</div>
    </>
  )
}

export function StaffCorrectionPage() {
  return <CorrectionPage staff />
}

// ======================= Mes résultats =======================

export function ResultsPage() {
  const exercises = useAsync(getExercises)
  return (
    <>
      <PageHeader title="Mes résultats" subtitle="Tous tes exercices, avec ton meilleur score." action={<Link to="/exercices/nouveau"><Button>✨ Nouvel exercice</Button></Link>} />
      <ErrorBox message={exercises.error} />
      {exercises.loading ? <Spinner /> : exercises.data?.length === 0 ? (
        <Card><p className="text-slate-500">Aucun exercice pour l'instant. Génère ton premier exercice !</p></Card>
      ) : (
        <Card className="overflow-x-auto p-0">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
              <tr><th className="p-3">Exercice</th><th className="p-3">Chapitre</th><th className="p-3">Type</th><th className="p-3">Niveau</th><th className="p-3">Tentatives</th><th className="p-3">Meilleur score</th></tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {exercises.data?.map((e) => (
                <tr key={e.id} className="hover:bg-slate-50">
                  <td className="p-3"><Link to={`/exercices/${e.id}`} className="font-medium text-navy-900 hover:text-turquoise-600">{e.title}</Link></td>
                  <td className="p-3 text-slate-600">{e.chapter_title}</td>
                  <td className="p-3">{TYPE_LABELS[e.exercise_type]}</td>
                  <td className="p-3">{DIFFICULTY_LABELS[e.difficulty]}</td>
                  <td className="p-3">{e.attempt_count}</td>
                  <td className="p-3"><Badge tone={scoreTone(e.best_percentage)}>{e.best_percentage === null ? 'non fait' : `${e.best_percentage} %`}</Badge></td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </>
  )
}
