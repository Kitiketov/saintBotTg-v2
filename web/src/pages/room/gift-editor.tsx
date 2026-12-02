import { useEffect, useRef, useState } from 'react';
import type { ChangeEvent, FormEvent } from 'react';

import type { components } from '../../shared/api';
import { ActionButton, BottomSheet, Field, TextArea } from '../../shared/ui';
import styles from './gift-editor.module.css';

type Item = components['schemas']['WishlistItem'];
type Media = components['schemas']['Media'];
type GiftRequest = components['schemas']['WishlistItemRequest'];

export function GiftEditor({ item, onSave, onDelete, onClose }: {
  item?: Item;
  onSave: (request: GiftRequest, files: ReadonlyMap<string, File>) => void;
  onDelete: () => void;
  onClose: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const titleRef = useRef<HTMLHeadingElement>(null);
  const picker = useRef<HTMLInputElement>(null);
  const files = useRef(new Map<string, { file: File; url: string }>());
  const [media, setMedia] = useState<Media[]>(item?.media ?? []);
  const [title, setTitle] = useState(item?.title ?? '');
  const [comment, setComment] = useState(item?.comment ?? '');
  const [url, setUrl] = useState(item?.url ?? '');
  const [confirmDelete, setConfirmDelete] = useState(false);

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
    const additions = Array.from(event.currentTarget.files ?? [])
      .filter((file) => file.type.startsWith('image/'))
      .map((file) => {
        const id = crypto.randomUUID();
        const url = URL.createObjectURL(file);
        files.current.set(id, { file, url });
        return { id, url, mime_type: file.type, size_bytes: file.size };
      });
    setMedia((current) => [...current, ...additions]);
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

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onSave({
      title: title.trim(),
      comment: comment.trim() || null,
      url: url.trim() || null,
      media_ids: media.map((photo) => photo.id),
    }, new Map(Array.from(files.current, ([id, { file }]) => [id, file])));
    dialog.current?.close();
  }

  return (
    <BottomSheet title={item ? 'Редактировать подарок' : 'Добавить подарок'} titleRef={titleRef} dialogRef={dialog} onClose={onClose}>
      <form className={styles.form} onSubmit={submit}>
        <label className={styles.name}>
          <span>Название подарка *</span>
          <Field required pattern={'.*\\S.*'} value={title} onChange={(event) => setTitle(event.target.value)} placeholder="Например, книга" />
        </label>
        <fieldset className={styles.photos}>
          <legend>Фото · необязательно</legend>
          <input ref={picker} type="file" accept="image/*" multiple hidden onChange={addPhotos} />
          <ActionButton variant="text" className={styles.secondary} onClick={() => picker.current?.click()}>+ Выбрать из галереи</ActionButton>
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
          <TextArea value={comment} onChange={(event) => setComment(event.target.value)} placeholder="Уточни цвет, размер или модель" />
        </label>
        <label className={styles.field}>
          <span>Ссылка · необязательно</span>
          <Field type="url" pattern={'[Hh][Tt][Tt][Pp][Ss]?://.+'} value={url} onChange={(event) => setUrl(event.target.value)} placeholder="https://…" />
        </label>
        <ActionButton type="submit">Сохранить</ActionButton>
        {item && (
          <ActionButton variant="dangerOutline" onClick={() => {
            if (!confirmDelete) {
              setConfirmDelete(true);
              return;
            }
            dialog.current?.close();
            onDelete();
          }}>{confirmDelete ? 'Подтвердить удаление' : 'Удалить подарок'}</ActionButton>
        )}
        <ActionButton variant="text" className={styles.secondary} onClick={() => dialog.current?.close()}>Отмена</ActionButton>
      </form>
    </BottomSheet>
  );
}
