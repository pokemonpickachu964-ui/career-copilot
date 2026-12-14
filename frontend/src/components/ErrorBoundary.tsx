import { Component, ErrorInfo, ReactNode } from "react";

interface State {
  error: Error | null;
}

export class ErrorBoundary extends Component<{ children: ReactNode }, State> {
  state: State = { error: null };

  static getDerivedStateFromError(error: Error): State {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    // eslint-disable-next-line no-console
    console.error("UI crash", error.name, info.componentStack);
  }

  render() {
    if (this.state.error) {
      return (
        <div className="mx-auto max-w-lg p-6">
          <div className="card p-6">
            <h1 className="text-lg font-bold text-slate-900 dark:text-slate-50">The page hit an error</h1>
            <p className="muted mt-2">
              Nothing was lost. Reload to continue, and if it happens again, tell us what you clicked.
            </p>
            <p className="mt-3 rounded-lg bg-slate-100 p-2 font-mono text-xs text-slate-600 dark:bg-slate-800 dark:text-slate-300">
              {this.state.error.name}: {this.state.error.message}
            </p>
            <div className="mt-4 flex gap-2">
              <button type="button" className="btn-primary" onClick={() => window.location.reload()}>
                Reload
              </button>
              <a className="btn-ghost" href="#/">
                Go home
              </a>
            </div>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
