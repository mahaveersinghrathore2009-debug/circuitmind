import type { CircuitComponent, Connection } from "./types";

/**
 * Replicates the backend's sync_hash exactly so the UI can tell, live,
 * whether generated code matches the current wiring.
 */
export async function computeSyncHash(board: string, components: CircuitComponent[], connections: Connection[]): Promise<string> {
  const comps = components
    .map((c) => `${c.id}:${c.part}`)
    .sort();
  const conns = connections
    .map((c) =>
      JSON.stringify({
        from: { component: c.from.component, pin: c.from.pin },
        id: c.id,
        to: { component: c.to.component, pin: c.to.pin },
      }),
    )
    .sort();
  const payload = JSON.stringify({ board, components: comps, connections: conns });
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(payload));
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("").slice(0, 16);
}
