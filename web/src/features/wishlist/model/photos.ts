import { deletePhoto, uploadPhoto } from '../api/media';

export async function uploadPhotos(
  ids: readonly string[],
  files: ReadonlyMap<string, File>,
  uploaded: string[],
  signal: AbortSignal,
) {
  const result = [...ids];
  const queue = ids.entries();
  let failure: { error: unknown } | undefined;

  async function upload() {
    while (!failure && !signal.aborted) {
      const next = queue.next();
      if (next.done) {
        return;
      }
      const [index, id] = next.value;
      const file = files.get(id);
      if (!file) {
        continue;
      }
      try {
        const media = await uploadPhoto(file, signal);
        uploaded.push(media.id);
        result[index] = media.id;
      } catch (error) {
        failure ??= { error };
      }
    }
  }

  await Promise.all([upload(), upload()]);
  signal.throwIfAborted();
  if (failure) {
    throw failure.error;
  }
  return result;
}

export async function discardPhotos(ids: readonly string[], signal: AbortSignal) {
  for (const id of ids) {
    if (signal.aborted) {
      return;
    }
    try {
      await deletePhoto(id, signal);
    } catch {
      // The server removes orphan uploads if a cleanup request fails.
    }
  }
}
