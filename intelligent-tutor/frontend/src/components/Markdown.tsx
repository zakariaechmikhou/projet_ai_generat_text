import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

/** Affiche du Markdown (réponses du tuteur, cours) : tableaux, listes, code, gras. Le HTML brut est ignoré. */
export function Markdown({ children }: { children: string }) {
  return (
    <div className="markdown">
      <ReactMarkdown remarkPlugins={[remarkGfm]}>{children}</ReactMarkdown>
    </div>
  )
}
