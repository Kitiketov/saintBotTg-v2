import { useEffect, useRef, useState } from 'react';
import type { ChangeEvent, FormEvent } from 'react';

import { MAX_GIFT_PHOTOS } from '../../features/wishlist';
import { apiMessage } from '../../shared/api';
import type { components } from '../../shared/api';
import { config } from '../../shared/config';
import { ActionButton, BottomSheet, Field, TextArea } from '../../shared/ui';
import styles from './gift-editor.module.css';

type Item = components['schemas']['WishlistItem'];
type Media = components['schemas']['Media'];
type GiftRequest = components['schemas']['WishlistItemRequest'];
const formats = new Set(['image/jpeg', 'image/png', 'image/webp']);

export function GiftEditor({ item, onSave, onDelete, onClose, onPendingChange }: {
  item?: Item;
  onSave: (request: GiftRequest, files: ReadonlyMap<string, File>) => void | Promise<void>;
  onDelete: () => void | Promise<void>;
  onClose: () => void;
  onPendingChange?: (pending: boolean) => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const titleRef = useRef<HTMLHeadingElement>(null);
  const picker = useRef<HTMLInputElement>(null);
  const busy = useRef(false);
  const files = useRef(new Map<string, { file: File; url: string }>());
  const [media, setMedia] = useState<Media[]>(item?.media ?? []);
  const [title, setTitle] = useState(item?.title ?? '');
  const [comment, setComment] = useState(item?.comment ?? '');
  const [url, setUrl] = useState(item?.url ?? '');
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  const mediaChanged = item?.media.length !== media.length
    || media.some((photo, index) => item?.media[index]?.id !== photo.id);
  const tooManyPhotos = mediaChanged && media.length > MAX_GIFT_PHOTOS;

  useEffect(() => {
    const currentDialog = dialog.current;
    const pendingFiles = files.current;
    currentDialog?.showModal();
    titleRef.current?.focus();
    return () => {
      for (const { url } of pendingFiles.values()) URL.revokeObjectURL(url);
      pendingFiles.clear();
    };
  }, []);

  function addPhotos(event: ChangeEvent<HTMLInputElement>) {
    let problem = '';
    const available = Math.max(0, MAX_GIFT_PHOTOS - media.length);
    const selected = Array.from(event.currentTarget.files ?? [])
      .filter((file) => {
        const supported = formats.has(file.type) || (!file.type && /\.(jpe?g|png|webp)$/i.test(file.name));
        if (!supported) problem = 'Выбери фото в формате JPEG, PNG или WebP.';
        else if (file.size > config.mediaMaxBytes) problem = 'Файл слишком большой.';
        return supported && file.size <= config.mediaMaxBytes;
      });
    if (selected.length > available) problem = 'В одном подарке может быть до пяти фото.';
    const additions = selected.slice(0, available)
      .map((file) => {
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
    if (busy.current) return;
    busy.current = true;
    setPending(true);
    onPendingChange?.(true);
    setError('');
    try {
      await task();
      dialog.current?.close();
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
    if (tooManyPhotos) return;
    void complete(() => onSave({
      title: title.trim(),
      comment: comment.trim() || null,
      url: url.trim() || null,
      ...(mediaChanged ? { media_ids: media.map((photo) => photo.id) } : {}),
    }, new Map(Array.from(files.current, ([id, { file }]) => [id, file]))));
  }

  return (
    <BottomSheet title={item ? 'Редактировать подарок' : 'Добавить подарок'} titleRef={titleRef} dialogRef={dialog} onClose={onClose} locked={pending}>
      <form className={styles.form} onSubmit={submit} aria-busy={pending}>
        <label className={styles.name}>
          <span>Название подарка *</span>
          <Field disabled={pending} required pattern={'.*\\S.*'} value={title} onChange={(event) => setTitle(event.target.value)} placeholder="Например, книга" />
        </label>
        <fieldset className={styles.photos} disabled={pending}>
          <legend>Фото · до {MAX_GIFT_PHOTOS}</legend>
          <input ref={picker} type="file" accept="image/jpeg,image/png,image/webp,.jpg,.jpeg,.png,.webp" multiple hidden onChange={addPhotos} />
          <ActionButton variant="text" className={styles.secondary} disabled={media.length >= MAX_GIFT_PHOTOS} onClick={() => picker.current?.click()}>+ Выбрать из галереи</ActionButton>
          {media.length > 0 && (
            <ul className={styles.previews}>
              {media.map((photo, index) => (
                <li key={photo.id}>
                  <img src={photo.url} alt={`Фото ${index + 1}`} />
                  <button type="button" onClick={() => removePhoto(photo.id)} aria-label={`Удалить фото ${index + 1}`}>×</button>
                </li>
              ))}
            </ul>
          )}
        </fieldset>
        <label className={styles.field}>
          <span>Комментарий · необязательно</span>
          <TextArea disabled={pending} value={comment} onChange={(event) => setComment(event.target.value)} placeholder="Уточни цвет, размер или модель" />
        </label>
        <label className={styles.field}>
          <span>Ссылка · необязательно</span>
          <Field disabled={pending} type="url" pattern={'[Hh][Tt][Tt][Pp][Ss]?://.+'} value={url} onChange={(event) => setUrl(event.target.value)} placeholder="https://…" />
        </label>
        {error && <p role="alert">{error}</p>}
        <ActionButton type="submit" disabled={pending || tooManyPhotos}>{pending ? 'Подожди…' : 'Сохранить'}</ActionButton>
        {item && (
          <ActionButton variant="dangerOutline" disabled={pending} onClick={() => {
            if (!confirmDelete) {
              setConfirmDelete(true);
              return;
            }
            void complete(onDelete);
          }}>{confirmDelete ? 'Подтвердить удаление' : 'Удалить подарок'}</ActionButton>
        )}
        <ActionButton variant="text" className={styles.secondary} disabled={pending} onClick={() => dialog.current?.close()}>Отмена</ActionButton>
      </form>
    </BottomSheet>
  );
}
