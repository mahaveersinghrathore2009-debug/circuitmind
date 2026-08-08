import { useEffect } from "react";
import { useStore } from "./store";
import ProjectList from "./components/ProjectList";
import Builder from "./components/Builder";

export default function App() {
  const view = useStore((s) => s.view);
  const loadComponents = useStore((s) => s.loadComponents);

  useEffect(() => {
    loadComponents().catch(console.error);
  }, [loadComponents]);

  return view === "projects" ? <ProjectList /> : <Builder />;
}
