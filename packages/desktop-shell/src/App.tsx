import { Component } from "solid-js";
import { WorkspaceView } from "./views/WorkspaceView";

/**
 * Root application component for the ALR Desktop Shell.
 *
 * Satisfies TDR-2 (Tauri v2 Desktop Runtime) and TDR-3 (SolidJS Frontend).
 * Architecture Rule 7: No Visualization Mutates Runtime State.
 * Architecture Rule 4: No Skipping the Event Bus.
 */
export const App: Component = () => {
  return (
    <div id="alr-app">
      <header>
        <h1>Autonomous Learning Runtime</h1>
      </header>
      <main>
        <WorkspaceView />
      </main>
    </div>
  );
};