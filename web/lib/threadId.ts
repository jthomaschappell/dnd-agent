const STORAGE_KEY = "ledger-thread-id";

export function getOrCreateThreadId(): string {
  if (typeof window === "undefined") {
    return "server";
  }
  let id = sessionStorage.getItem(STORAGE_KEY);
  if (!id) {
    id = crypto.randomUUID();
    sessionStorage.setItem(STORAGE_KEY, id);
  }
  return id;
}

/** New id for a fresh server thread; replaces the value in session storage. */
export function resetStoredThreadId(): string {
  const id = crypto.randomUUID();
  if (typeof window !== "undefined") {
    sessionStorage.setItem(STORAGE_KEY, id);
  }
  return id;
}
