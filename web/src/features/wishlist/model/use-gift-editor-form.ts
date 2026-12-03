import type { ChangeEvent, FormEvent } from 'react';
import { useEffect, useRef, useState } from 'react';

import type { Media } from '../../../entities/wishlist';
import { apiMessage } from '../../../shared/api';
import { config } from '../../../shared/config';
import type { GiftEditorModelProps } from './gift-editor-types';
import { MAX_GIFT_PHOTOS } from './validation';

const formats = new Set(['image/jpeg', 'image/png', 'image/webp']);

export function useGiftEditorForm({
  item,
  onSave,
  onDelete,
  onPendingChange,
  onSaved,
}: GiftEditorModelProps) {
  const busy = useRef(false);
  const files = useRef(new Map<string, { file: File; url: string }>());
  const [media, setMedia] = useState<Media[]>(item?.media ?? []);
  const [title, setTitle] = useState(item?.title ?? '');
  const [comment, setComment] = useState(item?.comment ?? '');
  const [url, setUrl] = useState(item?.url ?? '');
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  const mediaChanged =
    item?.media.length !== media.length ||
    media.some((photo, index) => item?.media[index]?.id !== photo.id);
  const tooManyPhotos = mediaChanged && media.length > MAX_GIFT_PHOTOS;

  useEffect(() => {
    const pendingFiles = files.current;
    return () => {
      for (const { url } of pendingFiles.values()) {
        URL.revokeObjectURL(url);
      }
      pendingFiles.clear();
    };
  }, []);

  function addPhotos(event: ChangeEvent<HTMLInputElement>) {
    let problem = '';
    const available = Math.max(0, MAX_GIFT_PHOTOS - media.length);
    const selected = Array.from(event.currentTarget.files ?? []).filter((file) => {
      const supported =
        formats.has(file.type) || (!file.type && /\.(jpe?g|png|webp)$/i.test(file.name));
      if (!supported) {
        problem = 'Выбери фото в формате JPEG, PNG или WebP.';
      } else if (file.size > config.mediaMaxBytes) {
        problem = 'Файл слишком большой.';
      }
      return supported && file.size <= config.mediaMaxBytes;
    });
    if (selected.length > available) {
      problem = 'В одном подарке может быть до пяти фото.';
    }
    const additions = selected.slice(0, available).map((file) => {
      const id = crypto.randomUUID();
      const url = URL.createObjectURL(file);
      files.current.set(id, { file, url });
      return { id, url, mime_type: file.type, size_bytes: file.size };
    });
    setMedia((current) => [...current, ...additions]);
    setError(problem);
    event.currentTarget.value = '';
  }

  function removePhoto(id: string) {
    const attachment = files.current.get(id);
    if (attachment) {
      URL.revokeObjectURL(attachment.url);
      files.current.delete(id);
    }
    setMedia((current) => current.filter((photo) => photo.id !== id));
  }

  async function complete(task: () => void | Promise<void>) {
    if (busy.current) {
      return;
    }
    busy.current = true;
    setPending(true);
    onPendingChange?.(true);
    setError('');
    try {
      await task();
      onSaved();
    } catch (error) {
      setError(apiMessage(error, 'Не удалось сохранить изменения подарка.'));
    } finally {
      busy.current = false;
      setPending(false);
      onPendingChange?.(false);
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (tooManyPhotos) {
      return;
    }
    void complete(() =>
      onSave(
        {
          title: title.trim(),
          comment: comment.trim() || null,
          url: url.trim() || null,
          ...(mediaChanged ? { media_ids: media.map((photo) => photo.id) } : {}),
        },
        new Map(Array.from(files.current, ([id, { file }]) => [id, file])),
      ),
    );
  }

  function requestDelete() {
    if (!confirmDelete) {
      setConfirmDelete(true);
      return;
    }
    void complete(onDelete);
  }
  return {
    media,
    title,
    setTitle,
    comment,
    setComment,
    url,
    setUrl,
    confirmDelete,
    pending,
    error,
    tooManyPhotos,
    addPhotos,
    removePhoto,
    submit,
    requestDelete,
  };
}
