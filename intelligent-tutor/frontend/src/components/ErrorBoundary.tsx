import { Component, type ErrorInfo, type ReactNode } from 'react'

interface Props {
  children: ReactNode
}
interface State {
  error: Error | null
}

/**
 * Barrière d'erreur : si un composant plante pendant l'affichage, on montre un message
 * et un bouton « Recharger » au lieu d'une page blanche. L'erreur est écrite dans la console.
 * (Les barrières d'erreur doivent être des composants classe en React.)
 */
export class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null }

  static getDerivedStateFromError(error: Error): State {
    return { error }
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('Erreur d’affichage interceptée :', error, info.componentStack)
  }

  render() {
    if (!this.state.error) return this.props.children
    return (
      <div className="mx-auto mt-10 max-w-lg rounded-2xl border border-red-200 bg-white p-6 text-center shadow-sm" role="alert">
        <p className="text-3xl">⚠️</p>
        <h1 className="mt-2 text-lg font-bold text-navy-900">Cette page a rencontré un problème</h1>
        <p className="mt-1 text-sm text-slate-500">
          Recharge la page. Si le problème persiste, note le message ci-dessous et signale-le.
        </p>
        <pre className="mt-4 overflow-x-auto rounded-lg bg-slate-50 p-3 text-left text-xs text-red-700">{this.state.error.message}</pre>
        <button
          onClick={() => window.location.reload()}
          className="mt-4 rounded-lg bg-turquoise-500 px-4 py-2 text-sm font-semibold text-white hover:bg-turquoise-600"
        >
          Recharger la page
        </button>
      </div>
    )
  }
}
