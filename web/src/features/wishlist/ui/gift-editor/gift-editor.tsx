import { useEffect, useRef } from 'react';

import { ActionButton, BottomSheet, Field, TextArea } from '../../../../shared/ui';
import { MAX_GIFT_PHOTOS } from '../../model/validation';
import styles from './gift-editor.module.css';
import type { GiftEditorProps } from '../../model/gift-editor-types';
import { useGiftEditorForm } from '../../model/use-gift-editor-form';

export function GiftEditor({ item, onSave, onDelete, onClose, onPendingChange }: GiftEditorProps) {
  const dialog = useRef<HTMLDialogElement>(null);
  const titleRef = useRef<HTMLHeadingElement>(null);
  const picker = useRef<HTMLInputElement>(null);
  const {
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
  } = useGiftEditorForm({
    item,
    onSave,
    onDelete,
    onPendingChange,
    onSaved: () => dialog.current?.close(),
  });
  useEffect(() => {
    dialog.current?.showModal();
    titleRef.current?.focus();
  }, []);
  return (
    <BottomSheet
      title={item ? 'Редактировать подарок' : 'Добавить подарок'}
      titleRef={titleRef}
      dialogRef={dialog}
      onClose={onClose}
      locked={pending}
    >
      <form className={styles.form} onSubmit={submit} aria-busy={pending}>
        <label className={styles.name}>
          <span>Название подарка *</span>
          <Field
            disabled={pending}
            required
            pattern={'.*\\S.*'}
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            placeholder="Например, книга"
          />
        </label>
        <fieldset className={styles.photos} disabled={pending}>
          <legend>Фото · до {MAX_GIFT_PHOTOS}</legend>
          <input
            ref={picker}
            type="file"
            accept="image/jpeg,image/png,image/webp,.jpg,.jpeg,.png,.webp"
            multiple
            hidden
            onChange={addPhotos}
          />
          <ActionButton
            variant="text"
            className={styles.secondary}
            disabled={media.length >= MAX_GIFT_PHOTOS}
            onClick={() => picker.current?.click()}
          >
            + Выбрать из галереи
          </ActionButton>
          {media.length > 0 && (
            <ul className={styles.previews}>
              {media.map((photo, index) => (
                <li key={photo.id}>
                  <img src={photo.url} alt={`Фото ${index + 1}`} />
                  <button
                    type="button"
                    onClick={() => removePhoto(photo.id)}
                    aria-label={`Удалить фото ${index + 1}`}
                  >
                    ×
                  </button>
                </li>
              ))}
            </ul>
          )}
        </fieldset>
        <label className={styles.field}>
          <span>Комментарий · необязательно</span>
          <TextArea
            disabled={pending}
            value={comment}
            onChange={(event) => setComment(event.target.value)}
            placeholder="Уточни цвет, размер или модель"
          />
        </label>
        <label className={styles.field}>
          <span>Ссылка · необязательно</span>
          <Field
            disabled={pending}
            type="url"
            pattern={'[Hh][Tt][Tt][Pp][Ss]?://.+'}
            value={url}
            onChange={(event) => setUrl(event.target.value)}
            placeholder="https://…"
          />
        </label>
        {error && <p role="alert">{error}</p>}
        <ActionButton type="submit" disabled={pending || tooManyPhotos}>
          {pending ? 'Подожди…' : 'Сохранить'}
        </ActionButton>
        {item && (
          <ActionButton variant="dangerOutline" disabled={pending} onClick={requestDelete}>
            {confirmDelete ? 'Подтвердить удаление' : 'Удалить подарок'}
          </ActionButton>
        )}
        <ActionButton
          variant="text"
          className={styles.secondary}
          disabled={pending}
          onClick={() => dialog.current?.close()}
        >
          Отмена
        </ActionButton>
      </form>
    </BottomSheet>
  );
}
