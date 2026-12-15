const DB_NAME = "voiceassistant-offline-audio";
const STORE = "pending";
const MAX_AGE = 60 * 60 * 1000;

interface SavedFrame {
  key: [string, number];
  written: number;
  bytes: ArrayBuffer;
}

let connection: Promise<IDBDatabase> | undefined;

function database(): Promise<IDBDatabase> {
  if (!connection) {
    connection = new Promise((resolve, reject) => {
      const request = indexedDB.open(DB_NAME, 1);
      request.onupgradeneeded = () => { request.result.createObjectStore(STORE, { keyPath: "key" }); };
      request.onsuccess = () => {
        request.result.onversionchange = () => {
          request.result.close();
          connection = undefined;
        };
        resolve(request.result);
      };
      request.onerror = () => { connection = undefined; reject(request.error); };
      request.onblocked = () => { connection = undefined; reject(new Error("Offline storage is blocked")); };
    });
  }
  return connection;
}

/** Persist unacknowledged audio by user, live session, and recording turn. */
export class FrameStore {
  constructor(private readonly namespace: string) {}

  /** Read recent pending frames in the server's sequence order. */
  async read(): Promise<SavedFrame[]> {
    const db = await database();
    const store = db.transaction(STORE, "readwrite").objectStore(STORE);
    const active: SavedFrame[] = [];
    const cutoff = Date.now() - MAX_AGE;
    await this.complete(store.transaction, () => {
      const query = store.openCursor(this.range(Number.MAX_SAFE_INTEGER));
      query.onsuccess = () => {
        const cursor = query.result;
        if (!cursor) return;
        const frame = cursor.value as SavedFrame;
        if (frame.written < cutoff) cursor.delete();
        else active.push(frame);
        cursor.continue();
      };
    });
    return active;
  }

  /** Store a frame until the server acknowledges its sequence. */
  async write(sequence: number, bytes: ArrayBuffer): Promise<void> {
    const db = await database();
    const store = db.transaction(STORE, "readwrite").objectStore(STORE);
    await this.complete(store.transaction, () => {
      store.put({ key: [this.namespace, sequence], bytes, written: Date.now() } satisfies SavedFrame);
      if (sequence > 6000) store.delete(this.range(sequence - 6000));
    });
  }

  /** Remove acknowledged frames for this recording namespace. */
  async acknowledge(sequence: number): Promise<void> {
    const db = await database();
    const store = db.transaction(STORE, "readwrite").objectStore(STORE);
    await this.complete(store.transaction, () => store.delete(this.range(sequence)));
  }

  private range(last: number): IDBKeyRange {
    return IDBKeyRange.bound([this.namespace, 0], [this.namespace, last]);
  }

  private complete(transaction: IDBTransaction, execute: () => void): Promise<void> {
    return new Promise((resolve, reject) => {
      transaction.oncomplete = () => resolve();
      transaction.onabort = () => reject(transaction.error);
      execute();
    });
  }
}
