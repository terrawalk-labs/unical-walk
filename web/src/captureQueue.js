// One request per direction keeps cancellation and save conflicts local to one photo.
export function availableView(record, photo) {
  return !photo && !record?.photo && !record?.occluded && !record?.confirmed && !record?.registration &&
    !["lines","doors","windows","regions","points"].some(key => record?.[key]?.length);
}

export async function collectViews(jobs, {missing, capture, save, report, signal, waitUntil, setDeadline,
                                         cooldown = 10000, now = Date.now, sleep = ms => new Promise(resolve => setTimeout(resolve, ms))}) {
  let count = 0;
  for (const job of jobs) {
    if (!missing(job)) continue;
    while (!signal.aborted && waitUntil() > now()) {
      report(job, count, Math.ceil((waitUntil()-now()) / 1000));
      await sleep(Math.min(1000, waitUntil()-now()));
    }
    if (signal.aborted) break;
    if (!missing(job)) continue;
    report(job, count, 0);
    try {
      if (!await capture(job)) throw Error("Nessuna immagine ricevuta");
    } finally {
      setDeadline(now()+cooldown);
    }
    if (!await save()) throw Error("Coda sospesa. Verifica il salvataggio prima di riprendere.");
    count++;
  }
  return count;
}
