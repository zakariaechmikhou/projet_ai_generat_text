import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Markdown } from '../components/Markdown'
import { Badge, Button, Card, ErrorBox, PageHeader, Spinner } from '../components/ui'
import { useAsync } from '../hooks/useAsync'
import { getChapter, getChapters, getSubjects } from '../services/api'
import type { Subject } from '../types/api'

function SubjectCard({ subject }: { subject: Subject }) {
  const [open, setOpen] = useState(false)
  const chapters = useAsync(() => (open ? getChapters(subject.id) : Promise.resolve([])), [open, subject.id])
  return (
    <Card>
      <button className="flex w-full items-start justify-between gap-3 text-left" onClick={() => setOpen(!open)}>
        <div>
          <h2 className="text-lg font-semibold text-navy-900">{subject.name}</h2>
          <p className="text-sm text-slate-500">{subject.description}</p>
        </div>
        <Badge tone="turquoise">{subject.chapter_count} chapitres</Badge>
      </button>
      {open && (
        <div className="mt-4">
          {chapters.loading ? (
            <Spinner />
          ) : (
            <ol className="space-y-2">
              {chapters.data?.map((c) => (
                <li key={c.id}>
                  <Link to={`/cours/chapitre/${c.id}`} className="flex items-center gap-3 rounded-lg border border-slate-100 p-3 hover:border-turquoise-500 hover:bg-turquoise-500/5">
                    <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-navy-900 text-xs font-bold text-white">{c.position}</span>
                    <span className="text-sm font-medium text-navy-900">{c.title}</span>
                    <span className="ml-auto text-xs text-slate-400">{c.concepts.length} notions</span>
                  </Link>
                </li>
              ))}
            </ol>
          )}
        </div>
      )}
    </Card>
  )
}

export function LibraryPage() {
  const subjects = useAsync(getSubjects)
  return (
    <>
      <PageHeader title="Bibliothèque des cours" subtitle="Les cours sur lesquels s'appuie le tuteur. Clique sur une matière pour voir ses chapitres." />
      <ErrorBox message={subjects.error} />
      {subjects.loading ? <Spinner label="Chargement des matières…" /> : (
        <div className="grid gap-4 lg:grid-cols-2">{subjects.data?.map((s) => <SubjectCard key={s.id} subject={s} />)}</div>
      )}
    </>
  )
}

export function ChapterPage() {
  const { chapterId } = useParams()
  const chapter = useAsync(() => getChapter(Number(chapterId)), [chapterId])
  const c = chapter.data

  if (chapter.loading) return <Spinner label="Chargement du cours…" />
  if (chapter.error || !c) return <ErrorBox message={chapter.error ?? 'Chapitre introuvable'} />

  return (
    <>
      <Link to="/cours" className="text-sm text-turquoise-600 hover:underline">
        ← Bibliothèque
      </Link>
      <PageHeader
        title={c.title}
        subtitle={`${c.subject_name} · chapitre ${c.position}${c.level ? ` · niveau ${c.level}` : ''}`}
        action={
          <Link to={`/exercices/nouveau?subject=${c.subject_slug}&chapter=${c.slug}`}>
            <Button>✨ M'entraîner sur ce chapitre</Button>
          </Link>
        }
      />
      <div className="grid gap-6 lg:grid-cols-[1fr_16rem]">
        <Card>{c.content ? <Markdown>{c.content}</Markdown> : <p className="text-slate-500">Le contenu de ce chapitre n'est pas encore disponible.</p>}</Card>
        <div className="space-y-4">
          <Card>
            <h2 className="mb-2 text-sm font-semibold text-navy-900">Notions évaluées</h2>
            <div className="flex flex-wrap gap-1.5">
              {c.concepts.map((k) => (
                <Badge key={k} tone="turquoise">
                  {k}
                </Badge>
              ))}
            </div>
          </Card>
          <Card>
            <h2 className="mb-2 text-sm font-semibold text-navy-900">Sections</h2>
            <ul className="space-y-1 text-sm text-slate-600">
              {c.sections.map((s) => (
                <li key={s}>• {s}</li>
              ))}
            </ul>
          </Card>
        </div>
      </div>
    </>
  )
}
