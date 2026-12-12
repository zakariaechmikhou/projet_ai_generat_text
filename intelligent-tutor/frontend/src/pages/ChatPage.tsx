import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from 'react'
import { Link } from 'react-router-dom'
import { Markdown } from '../components/Markdown'
import { Badge, Button, ErrorBox, Spinner } from '../components/ui'
import { inputClass } from '../components/styles'
import { useAsync } from '../hooks/useAsync'
import { errorMessage, getConversation, getConversations, getSubjects, sendChat } from '../services/api'
import { LEVEL_LABELS, type Intent, type Level, type SourceRef } from '../types/api'

interface UiMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  sources?: SourceRef[] | null
  grounded?: boolean
  level?: Level | null
  mode?: 'grounded' | 'out_of_scope' | 'small_talk'
  intent?: Intent | null
}

/** Action proposée selon l'intention détectée (phase 14 : classifieur d'intentions). */
function IntentAction({ intent, subject }: { intent?: Intent | null; subject: string }) {
  const generator = `/exercices/nouveau${subject ? `?subject=${subject}` : ''}`
  if (intent === 'EXERCISE_GENERATION') {
    return (
      <Link to={generator} className="mt-3 inline-block">
        <Button className="px-3 py-1 text-xs">✨ Générer cet exercice (QCM ou question ouverte, avec correction)</Button>
      </Link>
    )
  }
  if (intent === 'ANSWER_CORRECTION') {
    return (
      <p className="mt-3 text-xs text-slate-500">
        💡 Pour une correction <strong>notée</strong> et suivie dans ta progression, <Link to={generator} className="text-turquoise-600 underline">génère un exercice</Link> et soumets tes réponses.
      </p>
    )
  }
  if (intent === 'COURSE_SUMMARY') {
    return (
      <p className="mt-3 text-xs text-slate-500">
        📚 Le cours complet est dans la <Link to="/cours" className="text-turquoise-600 underline">bibliothèque</Link>.
      </p>
    )
  }
  return null
}

const SUGGESTIONS = [
  "Qu'est-ce que le surapprentissage ?",
  'Quelle est la différence entre une liste et un tuple ?',
  "Comment fonctionne le mécanisme d'attention ?",
  'À quoi sert la validation croisée ?',
]

function Sources({ sources }: { sources: SourceRef[] }) {
  if (!sources.length) return null
  return (
    <div className="mt-3 border-t border-slate-100 pt-2">
      <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-400">Sources du cours</p>
      <ul className="space-y-1">
        {sources.map((s) => (
          <li key={`${s.chunk_id}-${s.number}`} className="text-xs text-slate-600">
            <span className="mr-1 font-semibold text-turquoise-600">[{s.number}]</span>
            {s.chapter_title} › {s.section}
          </li>
        ))}
      </ul>
    </div>
  )
}

export function ChatPage() {
  const conversations = useAsync(getConversations)
  const subjects = useAsync(getSubjects)
  const [conversationId, setConversationId] = useState<string | null>(null)
  const [messages, setMessages] = useState<UiMessage[]>([])
  const [input, setInput] = useState('')
  const [subject, setSubject] = useState('')
  const [level, setLevel] = useState<Level | ''>('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const bottomRef = useRef<HTMLDivElement>(null)

  // Accolades obligatoires : un effet ne doit rien renvoyer d'autre qu'une fonction de nettoyage.
  // (Dans les navigateurs récents, scrollIntoView renvoie une Promise : la renvoyer faisait planter
  // React avec « destroy is not a function ».)
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, busy])

  async function openConversation(id: string) {
    setError(null)
    try {
      const detail = await getConversation(id)
      setConversationId(id)
      setMessages(detail.messages.map((m) => ({ id: m.id, role: m.role, content: m.content, sources: m.sources })))
    } catch (e) {
      setError(errorMessage(e))
    }
  }

  function newConversation() {
    setConversationId(null)
    setMessages([])
    setError(null)
  }

  async function send(text: string) {
    const message = text.trim()
    if (!message || busy) return
    setInput('')
    setError(null)
    setMessages((m) => [...m, { id: `local-${Date.now()}`, role: 'user', content: message }])
    setBusy(true)
    try {
      const r = await sendChat({ message, conversation_id: conversationId, subject: subject || null, level: level || null })
      setMessages((m) => [...m, { id: r.message_id, role: 'assistant', content: r.answer, sources: r.sources, grounded: r.grounded, level: r.level_used, mode: r.mode, intent: r.intent }])
      if (!conversationId) {
        setConversationId(r.conversation_id)
        conversations.reload()
      }
    } catch (e) {
      setError(errorMessage(e))
      setMessages((m) => m.slice(0, -1)) // retire la question non traitée
      setInput(message)
    } finally {
      setBusy(false)
    }
  }

  function onSubmit(e: FormEvent) {
    e.preventDefault()
    send(input)
  }

  function onKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      send(input)
    }
  }

  return (
    <div className="grid h-[calc(100vh-4rem)] gap-4 lg:grid-cols-[16rem_1fr]">
      {/* Historique */}
      <aside className="hidden flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white lg:flex">
        <div className="border-b border-slate-100 p-3">
          <Button className="w-full" onClick={newConversation}>
            + Nouvelle conversation
          </Button>
        </div>
        <ul className="flex-1 overflow-y-auto p-2">
          {conversations.loading && <Spinner />}
          {conversations.data?.map((c) => (
            <li key={c.id}>
              <button
                onClick={() => openConversation(c.id)}
                className={`w-full truncate rounded-lg px-3 py-2 text-left text-sm ${
                  c.id === conversationId ? 'bg-turquoise-500/15 font-semibold text-navy-900' : 'text-slate-600 hover:bg-slate-50'
                }`}
              >
                {c.title}
              </button>
            </li>
          ))}
        </ul>
      </aside>

      {/* Conversation */}
      <section className="flex flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white">
        <div className="flex-1 space-y-4 overflow-y-auto p-4 md:p-6">
          {messages.length === 0 && (
            <div className="mx-auto max-w-xl py-10 text-center">
              <p className="text-4xl">🎓</p>
              <h1 className="mt-2 text-xl font-bold text-navy-900">Pose ta question au tuteur</h1>
              <p className="mt-1 text-sm text-slate-500">Les réponses s'appuient sur les cours et citent leurs sources.</p>
              <div className="mt-6 grid gap-2 sm:grid-cols-2">
                {SUGGESTIONS.map((s) => (
                  <button key={s} onClick={() => send(s)} className="rounded-xl border border-slate-200 p-3 text-left text-sm text-slate-600 hover:border-turquoise-500 hover:bg-turquoise-500/5">
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((m) =>
            m.role === 'user' ? (
              <div key={m.id} className="flex justify-end">
                <div className="max-w-[85%] whitespace-pre-wrap rounded-2xl rounded-br-sm bg-navy-900 px-4 py-2 text-sm text-white">{m.content}</div>
              </div>
            ) : (
              <div key={m.id} className="flex justify-start">
                <div className="max-w-[90%] rounded-2xl rounded-bl-sm border border-slate-200 bg-slate-50 px-4 py-3 text-sm">
                  {(m.mode === 'out_of_scope' || (m.level && !level)) && (
                    <div className="mb-2 flex flex-wrap gap-1.5">
                      {m.mode === 'out_of_scope' && <Badge tone="amber">Hors cours</Badge>}
                      {m.level && !level && <Badge tone="turquoise">Niveau adapté à ta progression : {LEVEL_LABELS[m.level]}</Badge>}
                    </div>
                  )}
                  <Markdown>{m.content}</Markdown>
                  {m.sources && <Sources sources={m.sources} />}
                  <IntentAction intent={m.intent} subject={subject} />
                </div>
              </div>
            ),
          )}
          {busy && <Spinner label="Le tuteur cherche dans les cours et rédige sa réponse…" />}
          <div ref={bottomRef} />
        </div>

        <form onSubmit={onSubmit} className="space-y-2 border-t border-slate-100 p-3">
          <ErrorBox message={error ?? subjects.error} />
          {/* Deux menus côte à côte (empilés sur mobile) */}
          <div className="grid gap-2 sm:grid-cols-2">
            <select className={inputClass} value={subject} onChange={(e) => setSubject(e.target.value)} aria-label="Matière">
              <option value="">Toutes les matières</option>
              {subjects.data?.map((s) => (
                <option key={s.id} value={s.slug}>
                  {s.name}
                </option>
              ))}
            </select>
            <select className={inputClass} value={level} onChange={(e) => setLevel(e.target.value as Level | '')} aria-label="Niveau">
              <option value="">Niveau : automatique</option>
              {(Object.keys(LEVEL_LABELS) as Level[]).map((l) => (
                <option key={l} value={l}>
                  Niveau : {LEVEL_LABELS[l]}
                </option>
              ))}
            </select>
          </div>
          <div className="flex gap-2">
            <textarea
              className={`${inputClass} min-h-[44px] resize-none`}
              rows={2}
              maxLength={2000}
              placeholder="Écris ta question… (Entrée pour envoyer, Maj+Entrée pour un retour à la ligne)"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={onKeyDown}
            />
            <Button type="submit" disabled={busy || !input.trim()}>
              Envoyer
            </Button>
          </div>
        </form>
      </section>
    </div>
  )
}
