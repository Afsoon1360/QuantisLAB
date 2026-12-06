import { Component, type ErrorInfo, type ReactNode } from 'react';

import { ServerErrorPage } from '../pages/errors/ErrorPages';

interface Props {
  children: ReactNode;
}

interface State {
  hasError: boolean;
}

/**
 * Catches a rendering failure and shows the Persian 500 page instead of a blank screen
 * (011 FR-007). Nothing about the failure is written to the browser console or storage.
 */
export default class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false };

  static getDerivedStateFromError(): State {
    return { hasError: true };
  }

  componentDidCatch(_error: Error, _info: ErrorInfo): void {
    // Deliberately no console output: the message may contain a file name or a value.
  }

  render(): ReactNode {
    if (this.state.hasError) {
      return <ServerErrorPage />;
    }
    return this.props.children;
  }
}
